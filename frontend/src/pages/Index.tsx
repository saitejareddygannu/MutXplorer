import React from 'react';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import { Logo, DnaBackground, FeatureCard } from '@/components/MutXplorerBranding';
import { GeneSearch, VcfUpload, InputToggle } from '@/components/InputForms';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { useToast } from '@/components/ui/use-toast';
import {
  Dna, Database, Brain, ChartScatter, Shield, Zap,
  FileText, Github, BookOpen, ArrowRight, LogOut
} from 'lucide-react';
import * as api from '@/lib/api';
import { useAuth } from '@/lib/auth-context';
import { transformAnalysisResult } from '@/lib/transforms';

export default function Index() {
  const navigate = useNavigate();
  const { toast } = useToast();
  const { logout } = useAuth();
  const [inputMode, setInputMode] = React.useState<'gene' | 'vcf'>('gene');
  const [isLoading, setIsLoading] = React.useState(false);

  const handleGeneSearch = async (gene: string) => {
    setIsLoading(true);
    try {
      const result = await api.analyzeGene(gene);

      // Handle no_data response from backend
      if (result.status === 'no_data') {
        toast({
          variant: "destructive",
          title: `No Data for ${gene}`,
          description: result.message || "This gene is not in the database. Try EGFR, KRAS, BRAF, ATM, or APC.",
        });
        return;
      }

      const transformed = transformAnalysisResult(result);
      navigate(`/analysis/${gene}`, { state: { analysis: transformed } });
    } catch (error: any) {
      toast({
        variant: "destructive",
        title: "Analysis Failed",
        description: error.message || "Failed to analyze gene. Please try again.",
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleVcfUpload = async (file: File) => {
    setIsLoading(true);
    try {
      const result = await api.analyzeVcf(file);
      const transformed = transformAnalysisResult(result);
      navigate('/analysis/VCF_UPLOAD', { state: { analysis: transformed, fileName: file.name } });
    } catch (error: any) {
      toast({
        variant: "destructive",
        title: "VCF Upload Failed",
        description: error.message || "Failed to process VCF file. Please try again.",
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-background">
      <DnaBackground />

      {/* Header */}
      <header className="relative z-10 border-b bg-background/80 backdrop-blur-sm">
        <div className="container mx-auto flex h-16 items-center justify-between px-4">
          <Logo size="md" />
          <nav className="hidden items-center gap-6 md:flex">
            <a href="#features" className="text-sm text-muted-foreground transition-colors hover:text-foreground">
              Features
            </a>
            <a href="#about" className="text-sm text-muted-foreground transition-colors hover:text-foreground">
              About
            </a>
            <Button variant="outline" size="sm">
              <BookOpen className="mr-2 h-4 w-4" />
              Documentation
            </Button>
            <Button variant="ghost" size="icon">
              <Github className="h-5 w-5" />
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={logout}
              className="gap-2 text-destructive hover:text-destructive"
            >
              <LogOut className="h-4 w-4" />
              Logout
            </Button>
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative z-10 py-20 md:py-32">
        <div className="container mx-auto px-4">
          <motion.div
            className="mx-auto max-w-4xl text-center"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.2 }}
            >
              <Badge variant="info" className="mb-6 px-4 py-1.5 text-sm">
                <Zap className="mr-1 h-3 w-3" />
                Powered by Hybrid Ensemble ML + LLM
              </Badge>
            </motion.div>

            <h1 className="mb-6 text-4xl font-bold tracking-tight text-foreground md:text-6xl lg:text-7xl">
              Mutation Hotspot
              <br />
              <span className="bg-gradient-to-r from-[hsl(172,66%,40%)] to-[hsl(199,89%,48%)] bg-clip-text text-transparent">
                Detection & Interpretation
              </span>
            </h1>

            <p className="mx-auto mb-12 max-w-2xl text-lg text-muted-foreground md:text-xl">
              Predict mutation pathogenicity using our Hybrid Ensemble model with
              SHAP explainability and AI-generated clinical interpretations.
            </p>

            {/* Input Section */}
            <motion.div
              className="mx-auto max-w-2xl rounded-2xl border bg-card p-6 shadow-lg md:p-8"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4 }}
            >
              <div className="mb-6 flex justify-center">
                <InputToggle mode={inputMode} onChange={setInputMode} />
              </div>

              {inputMode === 'gene' ? (
                <GeneSearch onSearch={handleGeneSearch} isLoading={isLoading} />
              ) : (
                <VcfUpload onUpload={handleVcfUpload} isLoading={isLoading} />
              )}
            </motion.div>

            {/* Quick stats */}
            <motion.div
              className="mt-12 flex flex-wrap items-center justify-center gap-8 text-sm text-muted-foreground"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.6 }}
            >
              <div className="flex items-center gap-2">
                <Database className="h-4 w-4 text-accent" />
                <span>100K+ ClinVar variants</span>
              </div>
              <div className="flex items-center gap-2">
                <ChartScatter className="h-4 w-4 text-accent" />
                <span>good prediction accuracy</span>
              </div>
              <div className="flex items-center gap-2">
                <Shield className="h-4 w-4 text-accent" />
                <span>HIPAA compliant</span>
              </div>
            </motion.div>
          </motion.div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="relative z-10 bg-muted/30 py-20">
        <div className="container mx-auto px-4">
          <motion.div
            className="mb-12 text-center"
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
          >
            <h2 className="mb-4 text-3xl font-bold text-foreground md:text-4xl">
              Advanced Analysis Pipeline
            </h2>
            <p className="mx-auto max-w-2xl text-muted-foreground">
              Comprehensive mutation analysis with state-of-the-art machine learning
              and natural language interpretation.
            </p>
          </motion.div>

          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            <FeatureCard
              icon={<Dna className="h-6 w-6" />}
              title="Hybrid Ensemble Model"
              description="Combines Random Forest and XGBoost for robust pathogenicity prediction trained on ClinVar and COSMIC datasets."
            />
            <FeatureCard
              icon={<ChartScatter className="h-6 w-6" />}
              title="SHAP Explainability"
              description="Transparent feature importance analysis showing exactly why each variant is classified as pathogenic or benign."
            />
            <FeatureCard
              icon={<Brain className="h-6 w-6" />}
              title="BioMedLM Summaries"
              description="AI-generated human-readable clinical interpretations that translate complex predictions into actionable insights."
            />
            <FeatureCard
              icon={<Database className="h-6 w-6" />}
              title="ClinVar Integration"
              description="Direct database lookups with sub-100ms query times for comprehensive variant annotation."
            />
            <FeatureCard
              icon={<FileText className="h-6 w-6" />}
              title="VCF Support"
              description="Upload and analyze complete VCF files with batch prediction and comprehensive reporting."
            />
            <FeatureCard
              icon={<Shield className="h-6 w-6" />}
              title="Clinical Ready"
              description="Export detailed PDF reports suitable for clinical review and documentation."
            />
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="relative z-10 py-20">
        <div className="container mx-auto px-4">
          <motion.div
            className="mx-auto max-w-3xl rounded-3xl bg-gradient-to-br from-[hsl(222,47%,11%)] via-[hsl(222,47%,15%)] to-[hsl(199,89%,20%)] p-8 text-center text-white shadow-2xl md:p-12"
            initial={{ opacity: 0, scale: 0.95 }}
            whileInView={{ opacity: 1, scale: 1 }}
            viewport={{ once: true }}
          >
            <h2 className="mb-4 text-3xl font-bold md:text-4xl">
              Ready to Analyze Your Variants?
            </h2>
            <p className="mb-8 text-lg text-white/80">
              Start with a gene symbol or upload your VCF file for comprehensive analysis.
            </p>
            <div className="flex flex-wrap justify-center gap-4">
              <Button
                variant="glass"
                size="lg"
                onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
              >
                Get Started
                <ArrowRight className="ml-2 h-5 w-5" />
              </Button>
              <Button variant="glass" size="lg">
                <BookOpen className="mr-2 h-5 w-5" />
                Read Docs
              </Button>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t bg-background py-8">
        <div className="container mx-auto px-4">
          <div className="flex flex-col items-center justify-between gap-4 md:flex-row">
            <Logo size="sm" />
            <p className="text-sm text-muted-foreground">
              © 2024 MutXplorer. Built for research purposes.
            </p>
            <div className="flex items-center gap-4">
              <a href="#" className="text-sm text-muted-foreground hover:text-foreground">
                Privacy
              </a>
              <a href="#" className="text-sm text-muted-foreground hover:text-foreground">
                Terms
              </a>
              <a href="#" className="text-sm text-muted-foreground hover:text-foreground">
                Contact
              </a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
