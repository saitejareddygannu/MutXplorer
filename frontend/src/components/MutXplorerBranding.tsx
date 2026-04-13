import React from 'react';
import { cn } from '@/lib/utils';
import { motion } from 'framer-motion';
import { Dna, Activity, Zap } from 'lucide-react';

interface LogoProps {
  className?: string;
  showText?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

export function Logo({ className, showText = true, size = 'md' }: LogoProps) {
  const sizeClasses = {
    sm: 'h-8 w-8',
    md: 'h-10 w-10',
    lg: 'h-14 w-14',
  };

  const textSizes = {
    sm: 'text-lg',
    md: 'text-xl',
    lg: 'text-2xl',
  };

  return (
    <div className={cn('flex items-center gap-3', className)}>
      <motion.div 
        className={cn(
          'relative flex items-center justify-center rounded-xl bg-gradient-to-br from-accent to-genomic-secondary p-2',
          sizeClasses[size]
        )}
        whileHover={{ scale: 1.05, rotate: 5 }}
        transition={{ type: 'spring', stiffness: 400, damping: 10 }}
      >
        <Dna className="h-full w-full text-white" strokeWidth={2.5} />
        <motion.div
          className="absolute -right-1 -top-1 h-3 w-3 rounded-full bg-pathogenic"
          animate={{ scale: [1, 1.2, 1] }}
          transition={{ duration: 2, repeat: Infinity }}
        />
      </motion.div>
      {showText && (
        <div className="flex flex-col">
          <span className={cn('font-bold tracking-tight text-foreground', textSizes[size])}>
            Mut<span className="text-accent">X</span>plorer
          </span>
          {size === 'lg' && (
            <span className="text-xs text-muted-foreground">
              Mutation Hotspot Detection
            </span>
          )}
        </div>
      )}
    </div>
  );
}

interface StatCardProps {
  icon: React.ReactNode;
  label: string;
  value: string | number;
  trend?: 'up' | 'down' | 'neutral';
  className?: string;
}

export function StatCard({ icon, label, value, trend, className }: StatCardProps) {
  return (
    <motion.div
      className={cn(
        'flex items-center gap-4 rounded-xl border bg-card p-4 shadow-sm',
        className
      )}
      whileHover={{ y: -2, boxShadow: '0 8px 25px -5px rgba(0,0,0,0.1)' }}
    >
      <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-accent/10 text-accent">
        {icon}
      </div>
      <div>
        <p className="text-sm text-muted-foreground">{label}</p>
        <p className="text-2xl font-bold text-foreground">{value}</p>
      </div>
    </motion.div>
  );
}

interface FeatureCardProps {
  icon: React.ReactNode;
  title: string;
  description: string;
  className?: string;
}

export function FeatureCard({ icon, title, description, className }: FeatureCardProps) {
  return (
    <motion.div
      className={cn(
        'group relative overflow-hidden rounded-2xl border bg-card p-6 shadow-sm transition-all duration-300 hover:border-accent/30 hover:shadow-lg',
        className
      )}
      whileHover={{ y: -4 }}
    >
      <div className="absolute inset-0 bg-gradient-to-br from-accent/5 via-transparent to-transparent opacity-0 transition-opacity duration-300 group-hover:opacity-100" />
      <div className="relative z-10">
        <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-accent/10 text-accent transition-colors duration-300 group-hover:bg-accent group-hover:text-white">
          {icon}
        </div>
        <h3 className="mb-2 text-lg font-semibold text-foreground">{title}</h3>
        <p className="text-sm leading-relaxed text-muted-foreground">{description}</p>
      </div>
    </motion.div>
  );
}

interface LoadingSpinnerProps {
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

export function LoadingSpinner({ size = 'md', className }: LoadingSpinnerProps) {
  const sizeClasses = {
    sm: 'h-4 w-4',
    md: 'h-8 w-8',
    lg: 'h-12 w-12',
  };

  return (
    <motion.div
      className={cn(sizeClasses[size], 'text-accent', className)}
      animate={{ rotate: 360 }}
      transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
    >
      <Dna className="h-full w-full" />
    </motion.div>
  );
}

interface AnalysisLoadingProps {
  message?: string;
}

export function AnalysisLoading({ message = 'Analyzing mutations...' }: AnalysisLoadingProps) {
  return (
    <motion.div
      className="flex flex-col items-center justify-center gap-6 py-16"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
    >
      <div className="relative">
        <motion.div
          className="h-20 w-20 rounded-full border-4 border-accent/20"
          animate={{ rotate: 360 }}
          transition={{ duration: 3, repeat: Infinity, ease: 'linear' }}
        />
        <motion.div
          className="absolute inset-0 flex items-center justify-center"
          animate={{ scale: [1, 1.1, 1] }}
          transition={{ duration: 1.5, repeat: Infinity }}
        >
          <Dna className="h-10 w-10 text-accent" />
        </motion.div>
      </div>
      <div className="text-center">
        <p className="text-lg font-medium text-foreground">{message}</p>
        <p className="mt-1 text-sm text-muted-foreground">
          Running Hybrid Ensemble prediction model...
        </p>
      </div>
      <div className="flex gap-2">
        {[0, 1, 2].map((i) => (
          <motion.div
            key={i}
            className="h-2 w-2 rounded-full bg-accent"
            animate={{ opacity: [0.3, 1, 0.3] }}
            transition={{ duration: 1, repeat: Infinity, delay: i * 0.2 }}
          />
        ))}
      </div>
    </motion.div>
  );
}

export function DnaBackground({ className }: { className?: string }) {
  return (
    <div className={cn('pointer-events-none absolute inset-0 overflow-hidden', className)}>
      <div className="dna-pattern absolute inset-0 opacity-30" />
      <motion.div
        className="absolute -right-20 -top-20 h-96 w-96 rounded-full bg-accent/5 blur-3xl"
        animate={{ scale: [1, 1.2, 1], opacity: [0.3, 0.5, 0.3] }}
        transition={{ duration: 8, repeat: Infinity }}
      />
      <motion.div
        className="absolute -bottom-20 -left-20 h-96 w-96 rounded-full bg-genomic-secondary/5 blur-3xl"
        animate={{ scale: [1.2, 1, 1.2], opacity: [0.3, 0.5, 0.3] }}
        transition={{ duration: 8, repeat: Infinity, delay: 4 }}
      />
    </div>
  );
}
