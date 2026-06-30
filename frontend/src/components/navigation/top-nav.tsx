import { Search } from "lucide-react";
import { useMemo, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import { ThemeToggle } from "../theme/theme-toggle";
import { Input } from "../ui/input";

const labels: Record<string, string> = {
  "/": "Dashboard",
  "/resolve": "Resolve Profile",
  "/canonical": "Canonical Profiles",
  "/pipeline-runs": "Pipeline Runs",
  "/health": "Health",
  "/metrics": "Metrics",
  "/admin": "Admin",
};

export function TopNav() {
  const location = useLocation();
  const navigate = useNavigate();
  const [quickSearch, setQuickSearch] = useState("");

  const heading = useMemo(() => {
    if (location.pathname.startsWith("/canonical/")) {
      return "Canonical Profile Detail";
    }
    return labels[location.pathname] || "Dev Profile Unifier";
  }, [location.pathname]);

  const pathMatches = useMemo(
    () =>
      Object.keys(labels).map((path) => ({
        path,
        label: labels[path].toLowerCase(),
      })),
    [],
  );

  const handleQuickSearch = () => {
    const value = quickSearch.trim();
    if (!value) return;

    if (value.startsWith("/")) {
      const lowered = value.toLowerCase();
      const direct = pathMatches.find((item) => item.path === lowered);
      if (direct) {
        navigate(direct.path);
        setQuickSearch("");
        return;
      }

      const byLabel = pathMatches.find((item) => item.label.includes(lowered.slice(1)));
      if (byLabel) {
        navigate(byLabel.path);
        setQuickSearch("");
        return;
      }
    }

    if (location.pathname.startsWith("/canonical")) {
      navigate({
        pathname: "/canonical",
        search: `?q=${encodeURIComponent(value)}`,
      });
      return;
    }

    navigate({
      pathname: "/resolve",
      search: `?identifier=${encodeURIComponent(value)}`,
    });
  };

  return (
    <header className="sticky top-0 z-30 border-b border-border/60 bg-background/95 backdrop-blur">
      <div className="flex h-16 items-center justify-between gap-4 px-4 lg:px-8">
        <div>
          <p className="text-xs uppercase tracking-[0.14em] text-muted-foreground">
            Production Frontend
          </p>
          <h2 className="text-lg font-semibold">{heading}</h2>
        </div>

        <div className="flex items-center gap-3">
          <div className="relative hidden md:block">
            <Search className="pointer-events-none absolute left-2 top-2.5 size-4 text-muted-foreground" />
            <Input
              className="w-64 pl-8"
              placeholder="Quick search (/metrics or username)"
              value={quickSearch}
              onChange={(event) => setQuickSearch(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  event.preventDefault();
                  handleQuickSearch();
                }
              }}
            />
          </div>
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}
