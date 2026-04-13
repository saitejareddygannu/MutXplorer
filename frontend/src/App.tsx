import { useState } from "react";
import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { ThemeProvider } from "next-themes";
import { AuthProvider, useAuth } from "@/lib/auth-context";
import { LoginForm } from "@/components/LoginForm";
import { RegisterForm } from "@/components/RegisterForm";
import Index from "./pages/Index";
import AnalysisPage from "./pages/AnalysisPage";
import NotFound from "./pages/NotFound";

const queryClient = new QueryClient();

function AppContent() {
    const { isAuthenticated, login, register } = useAuth();
    const [authMode, setAuthMode] = useState<'login' | 'register'>('login');

    if (!isAuthenticated) {
        return (
            <div className="min-h-screen bg-gradient-to-br from-background via-background to-muted flex items-center justify-center p-4">
                {authMode === 'login' ? (
                    <LoginForm
                        onLogin={login}
                        onSwitchToRegister={() => setAuthMode('register')}
                    />
                ) : (
                    <RegisterForm
                        onRegister={register}
                        onSwitchToLogin={() => setAuthMode('login')}
                    />
                )}
            </div>
        );
    }

    return (
        <BrowserRouter>
            <Routes>
                <Route path="/" element={<Index />} />
                <Route path="/analysis/:gene" element={<AnalysisPage />} />
                {/* ADD ALL CUSTOM ROUTES ABOVE THE CATCH-ALL "*" ROUTE */}
                <Route path="*" element={<NotFound />} />
            </Routes>
        </BrowserRouter>
    );
}

const App = () => (
    <QueryClientProvider client={queryClient}>
        <ThemeProvider attribute="class" defaultTheme="light" enableSystem>
            <AuthProvider>
                <TooltipProvider>
                    <Toaster />
                    <Sonner />
                    <AppContent />
                </TooltipProvider>
            </AuthProvider>
        </ThemeProvider>
    </QueryClientProvider>
);

export default App;
