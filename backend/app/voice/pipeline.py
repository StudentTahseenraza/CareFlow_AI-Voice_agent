"""The Pipecat voice pipeline (one instance per call).

  browser mic -> SmallWebRTC -> ElevenLabs STT -> [Silero VAD + turn aggregation]
      -> Gemini (function calling) -> ElevenLabs TTS -> SmallWebRTC -> browser speakers

Pipecat is imported inside run_bot() so the REST API and tests work without it installed.
"""
from __future__ import annotations

import asyncio
import logging

from sqlalchemy import select

from app.core.config import get_settings
from app.core.events import hub
from app.database.session import SessionLocal
from app.models.models import Doctor
from app.tools.appointment_tools import AppointmentTools
from app.tools.definitions import TOOL_DEFINITIONS
from app.voice.prompt import build_system_prompt
from app.voice.session import CallSession, registry

log = logging.getLogger("careflow.voice")

GREETING_INSTRUCTION = (
    "The patient has just joined the call. Greet them as CareFlow in one short sentence "
    "and ask for their phone number."
)


def _specialities() -> list[str]:
    with SessionLocal() as db:
        return sorted(set(db.scalars(select(Doctor.speciality).where(Doctor.is_active.is_(True)))))


def _make_tap(session: CallSession):
    """Frame processor that mirrors transcript text to the dashboard (and counts patient turns)."""
    from pipecat.frames.frames import (
        LLMFullResponseEndFrame,
        LLMFullResponseStartFrame,
        LLMTextFrame,
        TranscriptionFrame,
    )
    from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

    class TranscriptTap(FrameProcessor):
        def __init__(self) -> None:
            super().__init__()
            self._buf: list[str] = []

        async def process_frame(self, frame, direction: FrameDirection):
            await super().process_frame(frame, direction)
            if isinstance(frame, TranscriptionFrame):
                text = (frame.text or "").strip()
                if text:
                    session.user_turns += 1
                    hub.publish("transcript", call_id=session.call_id, role="user", text=text)
            elif isinstance(frame, LLMFullResponseStartFrame):
                self._buf = []
            elif isinstance(frame, LLMTextFrame):
                self._buf.append(frame.text)
            elif isinstance(frame, LLMFullResponseEndFrame):
                text = "".join(self._buf).strip()
                self._buf = []
                if text:
                    hub.publish("transcript", call_id=session.call_id, role="assistant", text=text)
            await self.push_frame(frame, direction)

    return TranscriptTap()


async def run_bot(connection, call_id: str) -> None:
    session = registry.get(call_id)
    if session is None:
        log.error("run_bot called for unknown call %s", call_id)
        return
    session.claimed = True
    cfg = get_settings()

    import aiohttp
    from pipecat.adapters.schemas.function_schema import FunctionSchema
    from pipecat.adapters.schemas.tools_schema import ToolsSchema
    from pipecat.audio.vad.silero import SileroVADAnalyzer
    from pipecat.audio.vad.vad_analyzer import VADParams
    from pipecat.frames.frames import LLMRunFrame
    from pipecat.pipeline.pipeline import Pipeline
    from pipecat.processors.aggregators.llm_context import LLMContext
    from pipecat.processors.aggregators.llm_response_universal import (
        LLMContextAggregatorPair,
        LLMUserAggregatorParams,
    )
    from pipecat.services.elevenlabs.stt import ElevenLabsSTTService
    from pipecat.services.elevenlabs.tts import ElevenLabsTTSService
    from pipecat.services.google.llm import GoogleLLMService
    from pipecat.services.llm_service import FunctionCallParams
    from pipecat.transcriptions.language import Language
    from pipecat.transports.base_transport import TransportParams

    try:  # newer Pipecat names
        from pipecat.pipeline.worker import PipelineParams, PipelineWorker as PipelineTask
        from pipecat.workers.runner import WorkerRunner as PipelineRunner
    except ImportError:  # classic names
        from pipecat.pipeline.runner import PipelineRunner
        from pipecat.pipeline.task import PipelineParams, PipelineTask
    try:
        from pipecat.transports.smallwebrtc.transport import SmallWebRTCTransport
    except ImportError:
        from pipecat.transports.network.small_webrtc import SmallWebRTCTransport

    tools = AppointmentTools(session)
    http = aiohttp.ClientSession()
    hub.publish("call_started", call_id=call_id)
    session.publish_state()

    try:
        transport = SmallWebRTCTransport(
            webrtc_connection=connection,
            params=TransportParams(audio_in_enabled=True, audio_out_enabled=True),
        )
        stt = ElevenLabsSTTService(
            api_key=cfg.elevenlabs_api_key,
            aiohttp_session=http,
            settings=ElevenLabsSTTService.Settings(model=cfg.elevenlabs_stt_model, language=Language.EN),
        )
        llm = GoogleLLMService(
            api_key=cfg.gemini_api_key,
            settings=GoogleLLMService.Settings(model=cfg.gemini_model, temperature=0.3),
        )
        tts = ElevenLabsTTSService(
            api_key=cfg.elevenlabs_api_key,
            settings=ElevenLabsTTSService.Settings(voice=cfg.elevenlabs_voice_id, model=cfg.elevenlabs_tts_model),
        )

        def make_handler(name: str):
            async def handler(params: FunctionCallParams):
                result = await tools.dispatch(name, params.arguments)
                await params.result_callback(result)

            return handler

        for d in TOOL_DEFINITIONS:
            llm.register_function(d["name"], make_handler(d["name"]))

        schema = ToolsSchema(
            standard_tools=[
                FunctionSchema(name=d["name"], description=d["description"],
                               properties=d["properties"], required=d["required"])
                for d in TOOL_DEFINITIONS
            ]
        )
        specialities = await asyncio.to_thread(_specialities)
        context = LLMContext(
            messages=[
                {"role": "system", "content": build_system_prompt(specialities)},
                {"role": "user", "content": GREETING_INSTRUCTION},
            ],
            tools=schema,
        )
        user_agg, assistant_agg = LLMContextAggregatorPair(
            context,
            user_params=LLMUserAggregatorParams(
                vad_analyzer=SileroVADAnalyzer(params=VADParams(stop_secs=0.5)),
            ),
        )

        pipeline = Pipeline([
            transport.input(),
            stt,
            _make_tap(session),   # patient transcript -> dashboard
            user_agg,
            llm,
            _make_tap(session),   # assistant text -> dashboard
            tts,
            transport.output(),
            assistant_agg,
        ])
        task = PipelineTask(pipeline, params=PipelineParams())

        async def stop() -> None:
            await task.cancel()

        session.stop = stop

        @transport.event_handler("on_client_connected")
        async def on_connected(_transport, _client):
            log.info("call %s: client connected", call_id)
            await task.queue_frames([LLMRunFrame()])

        @transport.event_handler("on_client_disconnected")
        async def on_disconnected(_transport, _client):
            log.info("call %s: client disconnected", call_id)
            await task.cancel()

        await PipelineRunner(handle_sigint=False).run(task)
    except Exception:
        log.exception("call %s crashed", call_id)
        hub.publish("call_error", call_id=call_id, message="The voice pipeline stopped unexpectedly. Check the server logs.")
    finally:
        await http.close()
        hub.publish("call_ended", call_id=call_id)
        registry.remove(call_id)
        log.info("call %s ended", call_id)
