import { Component, ErrorInfo, ReactNode } from "react";
import { AlertCircle } from "lucide-react";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message || "Unexpected rendering error." };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("TRACEFORGE ErrorBoundary caught:", error, info.componentStack);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="rounded-lg border border-[#E16D64]/60 bg-[#181C19] p-6">
          <div className="flex items-start gap-3">
            <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-[#E16D64]" />
            <div>
              <p className="font-mono text-xs uppercase tracking-wider text-[#E16D64]">
                UI Runtime Error
              </p>
              <p className="mt-1 text-sm text-[#F0F2EC]">{this.state.message}</p>
              <button
                type="button"
                onClick={() => this.setState({ hasError: false, message: "" })}
                className="mt-3 rounded border border-[#303832] bg-[#202622] px-3 py-1.5 font-mono text-xs text-[#F0F2EC] hover:border-[#C7F36B] hover:text-[#C7F36B]"
              >
                TRY AGAIN
              </button>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
