import { forwardRef, type InputHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(({ className, ...props }, ref) => (
  <input
    ref={ref}
    className={cn(
      "h-9 w-full rounded-md border border-ink-600 bg-ink-800 px-3 text-sm text-paper placeholder:text-faint",
      "transition-colors focus-visible:border-accent/60",
      className,
    )}
    {...props}
  />
));
Input.displayName = "Input";
