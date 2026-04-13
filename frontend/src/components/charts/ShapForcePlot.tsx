import Plot from 'react-plotly.js';
import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import type { ShapValue } from '@/types/genomic';
import { Info } from 'lucide-react';

interface ShapForcePlotProps {
    shapValues: ShapValue[];
    baseValue?: number;
    className?: string;
}

export function ShapForcePlot({
    shapValues,
    baseValue = 0.5,
    className
}: ShapForcePlotProps) {
    if (!shapValues || shapValues.length === 0) {
        return (
            <Card variant="elevated" className={className}>
                <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                        SHAP Force Plot
                        <Badge variant="warning" className="text-xs">No data</Badge>
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <div className="flex items-center justify-center py-12 text-sm text-muted-foreground">
                        <Info className="mr-2 h-4 w-4" />
                        No SHAP values available for visualization
                    </div>
                </CardContent>
            </Card>
        );
    }

    // Sort by absolute contribution (most impactful features first)
    const sortedValues = [...shapValues]
        .sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution))
        .slice(0, 10); // Top 10 features

    // Calculate cumulative effect
    let cumulative = baseValue;
    const positions = [baseValue];
    const labels = ['Base Value'];
    const contributions = [0];
    const colors: string[] = [];

    sortedValues.forEach(shap => {
        labels.push(shap.feature);
        contributions.push(shap.contribution);
        cumulative += shap.contribution;
        positions.push(cumulative);
        colors.push(shap.contribution > 0 ? 'red' : 'green');
    });

    // Add final prediction
    labels.push('Prediction');
    contributions.push(0);
    positions.push(cumulative);

    const plotData = [{
        type: 'waterfall' as const,
        orientation: 'v' as const,
        x: labels,
        y: contributions,
        base: baseValue,
        connector: {
            line: {
                color: 'hsl(var(--border))',
                width: 2
            }
        },
        increasing: { marker: { color: 'hsl(0, 72%, 51%)' } }, // Red for pathogenic
        decreasing: { marker: { color: 'hsl(142, 71%, 45%)' } }, // Green for benign
        totals: { marker: { color: 'hsl(217, 91%, 60%)' } }, // Blue for base/prediction
        textposition: 'outside' as const,
        text: contributions.map(c => c === 0 ? '' : (c > 0 ? '+' : '') + c.toFixed(3)),
        textfont: {
            size: 10,
            color: 'hsl(var(--foreground))'
        },
    }];

    const plotLayout = {
        showlegend: false,
        paper_bgcolor: 'transparent',
        plot_bgcolor: 'transparent',
        font: {
            family: 'Inter, sans-serif',
            color: 'hsl(var(--foreground))'
        },
        yaxis: {
            title: {
                text: 'Cumulative Feature Impact',
                font: { size: 12 }
            },
            gridcolor: 'hsl(var(--border))',
            zerolinecolor: 'hsl(var(--border))',
            tickfont: { size: 10 }
        },
        xaxis: {
            tickangle: -45,
            tickfont: { size: 10 },
            gridcolor: 'hsl(var(--border))'
        },
        margin: { l: 60, r: 20, t: 20, b: 120 },
        hovermode: 'closest' as const,
    };

    return (
        <motion.div
            className={className}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
        >
            <Card variant="elevated">
                <CardHeader>
                    <div className="flex items-center justify-between">
                        <CardTitle className="flex items-center gap-2">
                            SHAP Force Plot
                            <Badge variant="info" className="text-xs font-mono">
                                Top {sortedValues.length} features
                            </Badge>
                        </CardTitle>
                    </div>
                    <p className="text-sm text-muted-foreground">
                        Cumulative feature contributions from base value to final prediction
                    </p>
                </CardHeader>
                <CardContent>
                    <Plot
                        data={plotData}
                        layout={plotLayout}
                        config={{
                            responsive: true,
                            displayModeBar: false,
                        }}
                        style={{ width: '100%', height: '450px' }}
                        className="rounded-lg"
                    />
                    <div className="mt-4 flex items-center justify-center gap-6 text-xs text-muted-foreground">
                        <div className="flex items-center gap-2">
                            <div className="h-3 w-3 rounded bg-[hsl(0,72%,51%)]" />
                            <span>Increases pathogenicity</span>
                        </div>
                        <div className="flex items-center gap-2">
                            <div className="h-3 w-3 rounded bg-[hsl(142,71%,45%)]" />
                            <span>Decreases pathogenicity</span>
                        </div>
                        <div className="flex items-center gap-2">
                            <div className="h-3 w-3 rounded bg-[hsl(217,91%,60%)]" />
                            <span>Base/Prediction value</span>
                        </div>
                    </div>
                </CardContent>
            </Card>
        </motion.div>
    );
}
