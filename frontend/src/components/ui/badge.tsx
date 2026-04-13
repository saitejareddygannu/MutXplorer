import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2",
  {
    variants: {
      variant: {
        default:
          "border-transparent bg-primary text-primary-foreground hover:bg-primary/80",
        secondary:
          "border-transparent bg-secondary text-secondary-foreground hover:bg-secondary/80",
        destructive:
          "border-transparent bg-destructive text-destructive-foreground hover:bg-destructive/80",
        outline: 
          "text-foreground",
        // Clinical significance variants
        pathogenic:
          "border-transparent bg-[hsl(0,72%,51%)]/15 text-[hsl(0,72%,51%)] font-medium",
        likely_pathogenic:
          "border-transparent bg-[hsl(0,72%,51%)]/10 text-[hsl(0,72%,51%)]/90 font-medium",
        benign:
          "border-transparent bg-[hsl(142,71%,45%)]/15 text-[hsl(142,71%,45%)] font-medium",
        likely_benign:
          "border-transparent bg-[hsl(142,71%,45%)]/10 text-[hsl(142,71%,45%)]/90 font-medium",
        uncertain:
          "border-transparent bg-[hsl(45,93%,47%)]/15 text-[hsl(45,93%,47%)] font-medium",
        conflicting:
          "border-transparent bg-[hsl(262,83%,58%)]/15 text-[hsl(262,83%,58%)] font-medium",
        // Status badges
        success:
          "border-transparent bg-[hsl(142,71%,45%)]/15 text-[hsl(142,71%,45%)] font-medium",
        warning:
          "border-transparent bg-[hsl(45,93%,47%)]/15 text-[hsl(45,93%,47%)] font-medium",
        error:
          "border-transparent bg-[hsl(0,72%,51%)]/15 text-[hsl(0,72%,51%)] font-medium",
        info:
          "border-transparent bg-[hsl(199,89%,48%)]/15 text-[hsl(199,89%,48%)] font-medium",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return (
    <div className={cn(badgeVariants({ variant }), className)} {...props} />
  );
}

export { Badge, badgeVariants };
