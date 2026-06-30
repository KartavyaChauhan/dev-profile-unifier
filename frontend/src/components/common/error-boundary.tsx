import { AlertTriangle, RefreshCw } from "lucide-react";
import type { ReactNode } from "react";
import { Component } from "react";

import { Button } from "../ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../ui/card";

type Props = {
  children: ReactNode;
};

type State = {
  hasError: boolean;
};

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return (
        <Card className="mx-auto mt-10 max-w-2xl">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-red-300">
              <AlertTriangle className="size-5" />
              Something went wrong
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-muted-foreground">
              An unexpected UI error occurred. Try reloading this page.
            </p>
            <Button onClick={() => window.location.reload()}>
              <RefreshCw className="mr-2 size-4" />
              Reload
            </Button>
          </CardContent>
        </Card>
      );
    }

    return this.props.children;
  }
}
