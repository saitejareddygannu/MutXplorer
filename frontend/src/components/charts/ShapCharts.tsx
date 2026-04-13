import React, { useMemo } from 'react';
import Plot from 'react-plotly.js';
import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Info } from 'lucide-react';
import type { ShapValue } from '@/types/genomic';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';

interface ShapWaterfallPlotProps {
  shapValues: ShapValue[];
  baseValue?: number;
  className?: string;
}

export function ShapWaterfallPlot({ shapValues, baseValue = 0.5, className }: ShapWaterfallPlotProps) {
  const sortedValues = useMemo(() => 
    [...shapValues].sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution)),
    [shapValues]
  );

  const plotData = useMemo(() => {
    const features = sortedValues.map(s => s.feature);
    const contributions = sortedValues.map(s => s.contribution);

    return [{
      type: 'waterfall' as const,
      orientation: 'h' as const,
      y: features,
      x: contributions,
      connector: { line: { color: '#e2e8f0' } },
      decreasing: { marker: { color: '#22c55e' } },
      increasing: { marker: { color: '#ef4444' } },
      textposition: 'outside' as const,
      text: contributions.map(c => c > 0 ? `+${(c * 100).toFixed(1)}%` : `${(c * 100).toFixed(1)}%`),
      hovertemplate: '%{y}<br>Contribution: %{x:.3f}<extra></extra>',
    }];
  }, [sortedValues]);

  const plotLayout = useMemo(() => ({
    xaxis: {
      title: { text: 'SHAP Contribution' },
      zeroline: true,
      zerolinecolor: '#94a3b8',
      zerolinewidth: 2,
      showgrid: true,
      gridcolor: '#e2e8f0',
    },
    yaxis: {
      automargin: true,
    },
    margin: { l: 140, r: 60, t: 20, b: 50 },
    plot_bgcolor: 'white',
    paper_bgcolor: 'white',
    showlegend: false,
  }), []);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className={className}
    >
      <Card variant="elevated">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                SHAP Feature Importance
                <Tooltip>
                  <TooltipTrigger>
                    <Info className="h-4 w-4 text-muted-foreground" />
                  </TooltipTrigger>
                  <TooltipContent className="max-w-xs">
                    <p>SHAP (SHapley Additive exPlanations) values show how each feature contributes to the prediction. Red bars increase pathogenicity, green bars decrease it.</p>
                  </TooltipContent>
                </Tooltip>
              </CardTitle>
              <CardDescription>
                Feature contributions to pathogenicity prediction
              </CardDescription>
            </div>
            <div className="flex gap-2">
              <Badge variant="error" className="text-xs">↑ Pathogenic</Badge>
              <Badge variant="success" className="text-xs">↓ Benign</Badge>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <Plot
            data={plotData}
            layout={plotLayout}
            config={{ responsive: true, displayModeBar: false }}
            style={{ width: '100%', height: '350px' }}
          />
        </CardContent>
      </Card>
    </motion.div>
  );
}

interface ShapBarChartProps {
  shapValues: ShapValue[];
  className?: string;
}

export function ShapBarChart({ shapValues, className }: ShapBarChartProps) {
  const sortedValues = useMemo(() => 
    [...shapValues].sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution)),
    [shapValues]
  );

  const plotData = useMemo(() => [{
    type: 'bar' as const,
    orientation: 'h' as const,
    y: sortedValues.map(s => s.feature),
    x: sortedValues.map(s => Math.abs(s.contribution)),
    marker: {
      color: sortedValues.map(s => s.contribution > 0 ? '#ef4444' : '#22c55e'),
      line: { color: 'white', width: 1 },
    },
    text: sortedValues.map(s => `${s.contribution > 0 ? '+' : ''}${(s.contribution * 100).toFixed(1)}%`),
    textposition: 'outside' as const,
    hovertemplate: sortedValues.map(s => 
      `<b>${s.feature}</b><br>` +
      `Value: ${s.value}<br>` +
      `Contribution: ${s.contribution > 0 ? '+' : ''}${(s.contribution * 100).toFixed(1)}%<br>` +
      `<i>${s.description}</i><extra></extra>`
    ),
  }], [sortedValues]);

  const plotLayout = useMemo(() => ({
    xaxis: {
      title: { text: 'Absolute SHAP Value' },
      showgrid: true,
      gridcolor: '#e2e8f0',
    },
    yaxis: {
      automargin: true,
    },
    margin: { l: 140, r: 80, t: 20, b: 50 },
    plot_bgcolor: 'white',
    paper_bgcolor: 'white',
  }), []);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.1 }}
      className={className}
    >
      <Card variant="elevated">
        <CardHeader className="pb-2">
          <CardTitle className="text-base">Feature Importance (Absolute)</CardTitle>
          <CardDescription>
            Ranked by impact magnitude
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Plot
            data={plotData}
            layout={plotLayout}
            config={{ responsive: true, displayModeBar: false }}
            style={{ width: '100%', height: '320px' }}
          />
        </CardContent>
      </Card>
    </motion.div>
  );
}

interface ShapFeatureListProps {
  shapValues: ShapValue[];
  className?: string;
}

export function ShapFeatureList({ shapValues, className }: ShapFeatureListProps) {
  const sortedValues = useMemo(() => 
    [...shapValues].sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution)).slice(0, 5),
    [shapValues]
  );

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.2 }}
      className={className}
    >
      <Card variant="elevated">
        <CardHeader className="pb-2">
          <CardTitle className="text-base">Top Contributing Features</CardTitle>
          <CardDescription>
            Key factors influencing the prediction
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {sortedValues.map((shap, index) => (
              <motion.div
                key={shap.feature}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.1 }}
                className="flex items-start gap-3 rounded-lg border p-3"
              >
                <div 
                  className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-bold text-white ${
                    shap.contribution > 0 ? 'bg-[hsl(0,72%,51%)]' : 'bg-[hsl(142,71%,45%)]'
                  }`}
                >
                  {index + 1}
                </div>
                <div className="flex-1">
                  <div className="flex items-center justify-between">
                    <p className="font-medium text-foreground">{shap.feature}</p>
                    <Badge 
                      variant={shap.contribution > 0 ? 'error' : 'success'}
                      className="font-mono text-xs"
                    >
                      {shap.contribution > 0 ? '+' : ''}{(shap.contribution * 100).toFixed(1)}%
                    </Badge>
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">{shap.description}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
