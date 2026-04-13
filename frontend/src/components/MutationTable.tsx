import React from 'react';
import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { ScrollArea } from '@/components/ui/scroll-area';
import { ChevronUp, ChevronDown, Filter } from 'lucide-react';
import type { Mutation, ClinicalSignificance } from '@/types/genomic';
import { cn } from '@/lib/utils';

interface MutationTableProps {
  mutations: Mutation[];
  className?: string;
}

const significanceLabels: Record<ClinicalSignificance, string> = {
  pathogenic: 'Pathogenic',
  likely_pathogenic: 'Likely Pathogenic',
  benign: 'Benign',
  likely_benign: 'Likely Benign',
  uncertain_significance: 'Uncertain',
  conflicting: 'Conflicting',
};

export function MutationTable({ mutations, className }: MutationTableProps) {
  const [sortField, setSortField] = React.useState<'position' | 'predictionScore'>('predictionScore');
  const [sortDir, setSortDir] = React.useState<'asc' | 'desc'>('desc');
  const [filter, setFilter] = React.useState<ClinicalSignificance | 'all'>('all');

  const sortedMutations = React.useMemo(() => {
    let filtered = filter === 'all' ? mutations : mutations.filter(m => m.clinicalSignificance === filter);
    return [...filtered].sort((a, b) => {
      const aVal = sortField === 'position' ? a.position : a.predictionScore;
      const bVal = sortField === 'position' ? b.position : b.predictionScore;
      return sortDir === 'asc' ? aVal - bVal : bVal - aVal;
    });
  }, [mutations, sortField, sortDir, filter]);

  const handleSort = (field: 'position' | 'predictionScore') => {
    if (sortField === field) {
      setSortDir(sortDir === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDir('desc');
    }
  };

  const SortIcon = ({ field }: { field: 'position' | 'predictionScore' }) => {
    if (sortField !== field) return null;
    return sortDir === 'asc' ? 
      <ChevronUp className="h-4 w-4" /> : 
      <ChevronDown className="h-4 w-4" />;
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.3 }}
      className={className}
    >
      <Card variant="elevated">
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Variant Details</CardTitle>
            <div className="flex items-center gap-2">
              <Filter className="h-4 w-4 text-muted-foreground" />
              <select
                value={filter}
                onChange={(e) => setFilter(e.target.value as ClinicalSignificance | 'all')}
                className="rounded-md border bg-background px-2 py-1 text-sm"
              >
                <option value="all">All ({mutations.length})</option>
                <option value="pathogenic">Pathogenic</option>
                <option value="likely_pathogenic">Likely Pathogenic</option>
                <option value="benign">Benign</option>
                <option value="likely_benign">Likely Benign</option>
                <option value="uncertain_significance">Uncertain</option>
                <option value="conflicting">Conflicting</option>
              </select>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <ScrollArea className="h-[400px]">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="w-[100px]">Chr</TableHead>
                  <TableHead 
                    className="cursor-pointer hover:text-foreground"
                    onClick={() => handleSort('position')}
                  >
                    <div className="flex items-center gap-1">
                      Position
                      <SortIcon field="position" />
                    </div>
                  </TableHead>
                  <TableHead>Change</TableHead>
                  <TableHead>Protein</TableHead>
                  <TableHead>Significance</TableHead>
                  <TableHead 
                    className="cursor-pointer text-right hover:text-foreground"
                    onClick={() => handleSort('predictionScore')}
                  >
                    <div className="flex items-center justify-end gap-1">
                      Score
                      <SortIcon field="predictionScore" />
                    </div>
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {sortedMutations.map((mutation, index) => (
                  <motion.tr
                    key={mutation.id}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: index * 0.02 }}
                    className="data-row"
                  >
                    <TableCell className="font-mono text-muted-foreground">
                      chr{mutation.chromosome}
                    </TableCell>
                    <TableCell className="font-mono">
                      {mutation.position.toLocaleString()}
                    </TableCell>
                    <TableCell className="font-mono">
                      <span className={cn(
                        mutation.refAllele === 'A' && 'text-green-500',
                        mutation.refAllele === 'T' && 'text-red-500',
                        mutation.refAllele === 'G' && 'text-amber-500',
                        mutation.refAllele === 'C' && 'text-blue-500',
                      )}>{mutation.refAllele}</span>
                      {' > '}
                      <span className={cn(
                        mutation.altAllele === 'A' && 'text-green-500',
                        mutation.altAllele === 'T' && 'text-red-500',
                        mutation.altAllele === 'G' && 'text-amber-500',
                        mutation.altAllele === 'C' && 'text-blue-500',
                      )}>{mutation.altAllele}</span>
                    </TableCell>
                    <TableCell className="font-mono text-sm">
                      {mutation.proteinChange || '-'}
                    </TableCell>
                    <TableCell>
                      <Badge variant={mutation.clinicalSignificance === 'uncertain_significance' ? 'uncertain' : mutation.clinicalSignificance}>
                        {significanceLabels[mutation.clinicalSignificance]}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex items-center justify-end gap-2">
                        <div className="h-2 w-16 overflow-hidden rounded-full bg-muted">
                          <div 
                            className={cn(
                              'h-full rounded-full transition-all',
                              mutation.predictionScore > 0.8 ? 'bg-[hsl(0,72%,51%)]' :
                              mutation.predictionScore > 0.5 ? 'bg-[hsl(45,93%,47%)]' :
                              'bg-[hsl(142,71%,45%)]'
                            )}
                            style={{ width: `${mutation.predictionScore * 100}%` }}
                          />
                        </div>
                        <span className="w-12 text-right font-mono text-sm">
                          {(mutation.predictionScore * 100).toFixed(0)}%
                        </span>
                      </div>
                    </TableCell>
                  </motion.tr>
                ))}
              </TableBody>
            </Table>
          </ScrollArea>
        </CardContent>
      </Card>
    </motion.div>
  );
}
