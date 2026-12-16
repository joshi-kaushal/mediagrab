import * as React from 'react'
import { cn } from '#/lib/utils'

export interface ProgressProps extends React.HTMLAttributes<HTMLDivElement> {
  value?: number
}

const Progress = React.forwardRef<HTMLDivElement, ProgressProps>(
  ({ className, value = 0, ...props }, ref) => {
    const clamped = Math.min(100, Math.max(0, value))
    return (
      <div
        ref={ref}
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(clamped)}
        className={cn(
          'relative h-2.5 w-full overflow-hidden rounded-full bg-primary/15',
          className,
        )}
        {...props}
      >
        <div
          className="h-full rounded-full bg-gradient-to-r from-primary to-chart-2 transition-all duration-300 ease-out"
          style={{ width: `${clamped}%` }}
        />
      </div>
    )
  },
)
Progress.displayName = 'Progress'

export { Progress }
