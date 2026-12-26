import { Component, type ErrorInfo, type ReactNode } from "react";
import { Button } from "@/components/ui";

/** Last resort for unexpected rendering errors, so the visitor never sees a blank page. */
export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("The page crashed", error, info.componentStack);
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <main className="shell py-20">
        <h1 className="text-3xl">This page stopped working</h1>
        <p className="mt-3 max-w-prose text-muted">Reload to continue. Your cart and account are safe.</p>
        <Button className="mt-6" onClick={() => window.location.reload()}>
          Reload page
        </Button>
      </main>
    );
  }
}
