import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Search, Upload, FileText, ArrowRight, Dna, X, AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import { popularGenes } from '@/lib/mockData';

interface GeneSearchProps {
  onSearch: (gene: string) => void;
  isLoading?: boolean;
}

export function GeneSearch({ onSearch, isLoading }: GeneSearchProps) {
  const [query, setQuery] = useState('');
  const [showSuggestions, setShowSuggestions] = useState(false);

  const filteredGenes = query
    ? popularGenes.filter((g) => g.toLowerCase().includes(query.toLowerCase()))
    : popularGenes.slice(0, 8);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) {
      onSearch(query.toUpperCase().trim());
      setShowSuggestions(false);
    }
  };

  const handleSelectGene = (gene: string) => {
    setQuery(gene);
    onSearch(gene);
    setShowSuggestions(false);
  };

  return (
    <form onSubmit={handleSubmit} className="w-full">
      <div className="relative">
        <div className="relative flex gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-muted-foreground" />
            <Input
              type="text"
              placeholder="Enter gene symbol (e.g., BRCA1, TP53, EGFR)"
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setShowSuggestions(true);
              }}
              onFocus={() => setShowSuggestions(true)}
              className="h-14 pl-12 pr-4 text-lg shadow-sm focus:shadow-md"
              disabled={isLoading}
            />
          </div>
          <Button 
            type="submit" 
            variant="hero" 
            size="lg" 
            className="h-14 px-8"
            disabled={isLoading || !query.trim()}
          >
            {isLoading ? (
              <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
              >
                <Dna className="h-5 w-5" />
              </motion.div>
            ) : (
              <>
                Analyze
                <ArrowRight className="ml-2 h-5 w-5" />
              </>
            )}
          </Button>
        </div>

        <AnimatePresence>
          {showSuggestions && filteredGenes.length > 0 && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              className="absolute top-full z-50 mt-2 w-full rounded-xl border bg-card p-4 shadow-lg"
            >
              <p className="mb-3 text-xs font-medium uppercase tracking-wider text-muted-foreground">
                Popular Genes
              </p>
              <div className="flex flex-wrap gap-2">
                {filteredGenes.map((gene) => (
                  <Button
                    key={gene}
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => handleSelectGene(gene)}
                    className="font-mono text-sm hover:border-accent hover:bg-accent/10 hover:text-accent"
                  >
                    {gene}
                  </Button>
                ))}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </form>
  );
}

interface VcfUploadProps {
  onUpload: (file: File) => void;
  isLoading?: boolean;
}

export function VcfUpload({ onUpload, isLoading }: VcfUploadProps) {
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const validateFile = (file: File): boolean => {
    const validExtensions = ['.vcf', '.vcf.gz'];
    const isValid = validExtensions.some((ext) => file.name.toLowerCase().endsWith(ext));
    if (!isValid) {
      setError('Please upload a valid VCF file (.vcf or .vcf.gz)');
      return false;
    }
    if (file.size > 100 * 1024 * 1024) {
      setError('File size must be less than 100MB');
      return false;
    }
    setError(null);
    return true;
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0];
      if (validateFile(file)) {
        setSelectedFile(file);
      }
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      if (validateFile(file)) {
        setSelectedFile(file);
      }
    }
  };

  const handleSubmit = () => {
    if (selectedFile) {
      onUpload(selectedFile);
    }
  };

  const clearFile = () => {
    setSelectedFile(null);
    setError(null);
  };

  return (
    <div className="w-full space-y-4">
      <div
        className={cn(
          'relative flex min-h-[200px] cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed bg-card p-8 transition-all duration-200 focus-within:ring-2 focus-within:ring-ring focus-within:ring-offset-2',
          dragActive && 'border-accent bg-accent/5',
          selectedFile && 'border-benign bg-benign/5',
          error && 'border-pathogenic bg-pathogenic/5',
          !dragActive && !selectedFile && !error && 'border-border hover:border-accent/50 hover:bg-muted/50'
        )}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        <input
          type="file"
          accept=".vcf,.vcf.gz"
          onChange={handleChange}
          className="absolute inset-0 cursor-pointer opacity-0"
          disabled={isLoading}
        />

        {selectedFile ? (
          <motion.div
            initial={{ scale: 0.9, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className="flex flex-col items-center gap-4 text-center"
          >
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-benign/20">
              <FileText className="h-8 w-8 text-benign" />
            </div>
            <div>
              <p className="font-medium text-foreground">{selectedFile.name}</p>
              <p className="text-sm text-muted-foreground">
                {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
              </p>
            </div>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={(e) => {
                e.stopPropagation();
                clearFile();
              }}
              className="text-muted-foreground hover:text-pathogenic"
            >
              <X className="mr-1 h-4 w-4" />
              Remove
            </Button>
          </motion.div>
        ) : error ? (
          <motion.div
            initial={{ scale: 0.9, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className="flex flex-col items-center gap-4 text-center"
          >
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-pathogenic/20">
              <AlertCircle className="h-8 w-8 text-pathogenic" />
            </div>
            <p className="font-medium text-pathogenic">{error}</p>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={clearFile}
              className="text-muted-foreground"
            >
              Try again
            </Button>
          </motion.div>
        ) : (
          <div className="flex flex-col items-center gap-4 text-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-accent/10">
              <Upload className="h-8 w-8 text-accent" />
            </div>
            <div>
              <p className="text-lg font-medium text-foreground">
                Drop your VCF file here
              </p>
              <p className="mt-1 text-sm text-muted-foreground">
                or click to browse • Max 100MB • .vcf or .vcf.gz
              </p>
            </div>
          </div>
        )}
      </div>

      {selectedFile && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <Button
            onClick={handleSubmit}
            variant="hero"
            size="lg"
            className="w-full"
            disabled={isLoading}
          >
            {isLoading ? (
              <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
              >
                <Dna className="h-5 w-5" />
              </motion.div>
            ) : (
              <>
                Analyze VCF File
                <ArrowRight className="ml-2 h-5 w-5" />
              </>
            )}
          </Button>
        </motion.div>
      )}
    </div>
  );
}

interface InputToggleProps {
  mode: 'gene' | 'vcf';
  onChange: (mode: 'gene' | 'vcf') => void;
}

export function InputToggle({ mode, onChange }: InputToggleProps) {
  return (
    <div className="inline-flex rounded-lg border bg-muted p-1">
      <button
        type="button"
        onClick={() => onChange('gene')}
        className={cn(
          'flex items-center gap-2 rounded-md px-4 py-2 text-sm font-medium transition-all duration-200',
          mode === 'gene'
            ? 'bg-card text-foreground shadow-sm'
            : 'text-muted-foreground hover:text-foreground'
        )}
      >
        <Search className="h-4 w-4" />
        Search by Gene
      </button>
      <button
        type="button"
        onClick={() => onChange('vcf')}
        className={cn(
          'flex items-center gap-2 rounded-md px-4 py-2 text-sm font-medium transition-all duration-200',
          mode === 'vcf'
            ? 'bg-card text-foreground shadow-sm'
            : 'text-muted-foreground hover:text-foreground'
        )}
      >
        <Upload className="h-4 w-4" />
        Upload VCF
      </button>
    </div>
  );
}
