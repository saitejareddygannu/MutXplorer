import React, { useMemo } from 'react';
import Plot from 'react-plotly.js';
import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import type { Mutation, HotspotRegion } from '@/types/genomic';
import { mockGeneInfo } from '@/lib/mockData';

interface MutationLollipopPlotProps {
  mutations: Mutation[];
  gene: string;
  hotspots: HotspotRegion[];
  className?: string;
}

export function MutationLollipopPlot({ mutations, gene, hotspots, className }: MutationLollipopPlotProps) {
  const geneInfo = mockGeneInfo[gene] || mockGeneInfo.BRCA1;
  
  const plotData = useMemo(() => {
    const pathogenic = mutations.filter(m => 
      m.clinicalSignificance === 'pathogenic' || m.clinicalSignificance === 'likely_pathogenic'
    );
    const benign = mutations.filter(m => 
      m.clinicalSignificance === 'benign' || m.clinicalSignificance === 'likely_benign'
    );
    const uncertain = mutations.filter(m => 
      m.clinicalSignificance === 'uncertain_significance' || m.clinicalSignificance === 'conflicting'
    );

    const normalizePosition = (pos: number) => 
      ((pos - geneInfo.start) / (geneInfo.end - geneInfo.start)) * 100;

    const createTrace = (muts: Mutation[], color: string, name: string) => ({
      x: muts.map(m => normalizePosition(m.position)),
      y: muts.map(m => m.predictionScore * 100),
      mode: 'markers' as const,
      type: 'scatter' as const,
      name,
      marker: {
        color,
        size: 10,
        line: { color: 'white', width: 1 },
      },
      hovertemplate: muts.map(m => 
        `<b>${m.proteinChange || 'Unknown'}</b><br>` +
        `Position: ${m.position}<br>` +
        `Score: ${(m.predictionScore * 100).toFixed(1)}%<br>` +
        `${m.refAllele}>${m.altAllele}<extra></extra>`
      ),
    });

    return [
      createTrace(pathogenic, '#ef4444', 'Pathogenic'),
      createTrace(benign, '#22c55e', 'Benign'),
      createTrace(uncertain, '#f59e0b', 'Uncertain'),
    ];
  }, [mutations, geneInfo]);

  const plotLayout = useMemo(() => {
    const normalizePosition = (pos: number) => 
      ((pos - geneInfo.start) / (geneInfo.end - geneInfo.start)) * 100;

    const shapes = hotspots.map(h => ({
      type: 'rect' as const,
      xref: 'x' as const,
      yref: 'paper' as const,
      x0: normalizePosition(h.start),
      x1: normalizePosition(h.end),
      y0: 0,
      y1: 1,
      fillcolor: h.significance === 'high' ? 'rgba(239, 68, 68, 0.1)' : 
                 h.significance === 'medium' ? 'rgba(245, 158, 11, 0.1)' : 'rgba(34, 197, 94, 0.05)',
      line: { width: 0 },
    }));

    return {
      xaxis: {
        title: { text: 'Gene Position (%)' },
        showgrid: true,
        gridcolor: '#e2e8f0',
        zeroline: false,
        range: [0, 100],
      },
      yaxis: {
        title: { text: 'Pathogenicity Score (%)' },
        showgrid: true,
        gridcolor: '#e2e8f0',
        zeroline: false,
        range: [0, 100],
      },
      shapes,
      legend: {
        orientation: 'h' as const,
        yanchor: 'bottom' as const,
        y: 1.02,
        xanchor: 'right' as const,
        x: 1,
      },
      margin: { l: 60, r: 30, t: 40, b: 60 },
      plot_bgcolor: 'white',
      paper_bgcolor: 'white',
      hovermode: 'closest' as const,
    };
  }, [geneInfo, hotspots]);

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
              <CardTitle>Mutation Distribution</CardTitle>
              <CardDescription>
                Lollipop plot showing {mutations.length} variants across {gene}
              </CardDescription>
            </div>
            <div className="flex gap-2">
              {hotspots.filter(h => h.significance === 'high').length > 0 && (
                <Badge variant="error">
                  {hotspots.filter(h => h.significance === 'high').length} High-risk Hotspots
                </Badge>
              )}
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <Plot
            data={plotData}
            layout={plotLayout}
            config={{ 
              responsive: true, 
              displayModeBar: true,
              modeBarButtonsToRemove: ['lasso2d', 'select2d'],
            }}
            style={{ width: '100%', height: '400px' }}
          />
        </CardContent>
      </Card>
    </motion.div>
  );
}

interface MutationHeatmapProps {
  mutations: Mutation[];
  gene: string;
  className?: string;
}

export function MutationHeatmap({ mutations, gene, className }: MutationHeatmapProps) {
  const geneInfo = mockGeneInfo[gene] || mockGeneInfo.BRCA1;

  const plotData = useMemo(() => {
    const numBins = 50;
    const binSize = (geneInfo.end - geneInfo.start) / numBins;
    const bins = Array(numBins).fill(0).map(() => ({ count: 0, pathogenic: 0 }));

    mutations.forEach(m => {
      const binIndex = Math.min(
        Math.floor((m.position - geneInfo.start) / binSize),
        numBins - 1
      );
      if (binIndex >= 0 && binIndex < numBins) {
        bins[binIndex].count++;
        if (m.clinicalSignificance === 'pathogenic' || m.clinicalSignificance === 'likely_pathogenic') {
          bins[binIndex].pathogenic++;
        }
      }
    });

    const zData = [bins.map(b => b.count)];
    const colorscale: Array<[number, string]> = [
      [0, '#f1f5f9'],
      [0.25, '#67e8f9'],
      [0.5, '#14b8a6'],
      [0.75, '#f59e0b'],
      [1, '#ef4444'],
    ];

    return [{
      z: zData,
      type: 'heatmap' as const,
      colorscale,
      showscale: true,
      colorbar: {
        title: { text: 'Mutations' },
      },
      hovertemplate: 'Bin %{x}<br>Mutations: %{z}<extra></extra>',
    }];
  }, [mutations, geneInfo]);

  const plotLayout = useMemo(() => ({
    xaxis: {
      title: { text: 'Gene Region (bins)' },
      showgrid: false,
    },
    yaxis: {
      showticklabels: false,
      showgrid: false,
    },
    margin: { l: 40, r: 80, t: 20, b: 50 },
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
          <CardTitle className="text-base">Mutation Density Heatmap</CardTitle>
          <CardDescription>
            Density distribution across the gene
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Plot
            data={plotData}
            layout={plotLayout}
            config={{ responsive: true, displayModeBar: false }}
            style={{ width: '100%', height: '120px' }}
          />
        </CardContent>
      </Card>
    </motion.div>
  );
}

interface PieChartProps {
  mutations: Mutation[];
  className?: string;
}

export function SignificancePieChart({ mutations, className }: PieChartProps) {
  const plotData = useMemo(() => {
    const counts = {
      pathogenic: 0,
      likely_pathogenic: 0,
      benign: 0,
      likely_benign: 0,
      uncertain_significance: 0,
      conflicting: 0,
    };

    mutations.forEach(m => {
      counts[m.clinicalSignificance]++;
    });

    const labels = ['Pathogenic', 'Likely Pathogenic', 'Benign', 'Likely Benign', 'Uncertain', 'Conflicting'];
    const values = Object.values(counts);
    const colors = ['#ef4444', '#fb923c', '#22c55e', '#86efac', '#f59e0b', '#a855f7'];

    return [{
      values,
      labels,
      type: 'pie' as const,
      hole: 0.4,
      marker: { colors },
      textinfo: 'percent' as const,
      textposition: 'outside' as const,
      hovertemplate: '%{label}<br>%{value} variants<br>%{percent}<extra></extra>',
    }];
  }, [mutations]);

  const plotLayout = useMemo(() => ({
    showlegend: true,
    legend: {
      orientation: 'h' as const,
      yanchor: 'bottom' as const,
      y: -0.2,
      xanchor: 'center' as const,
      x: 0.5,
      font: { size: 10 },
    },
    margin: { l: 20, r: 20, t: 20, b: 60 },
    paper_bgcolor: 'white',
  }), []);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.2 }}
      className={className}
    >
      <Card variant="elevated">
        <CardHeader className="pb-2">
          <CardTitle className="text-base">Clinical Significance</CardTitle>
          <CardDescription>
            Distribution of variant classifications
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Plot
            data={plotData}
            layout={plotLayout}
            config={{ responsive: true, displayModeBar: false }}
            style={{ width: '100%', height: '280px' }}
          />
        </CardContent>
      </Card>
    </motion.div>
  );
}
