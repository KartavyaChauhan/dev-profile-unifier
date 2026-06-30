import {
  Activity,
  BarChart3,
  HeartPulse,
  LayoutDashboard,
  Orbit,
  Shield,
  Workflow,
} from "lucide-react";
import { NavLink } from "react-router-dom";

import type { NavItem } from "../../types/navigation";
import { cn } from "../../utils/cn";

const navItems: NavItem[] = [
  {
    label: "Dashboard",
    to: "/",
    icon: LayoutDashboard,
    description: "Overview",
  },
  {
    label: "Resolve Profile",
    to: "/resolve",
    icon: Orbit,
    description: "Pipeline execution",
  },
  {
    label: "Canonical Profiles",
    to: "/canonical",
    icon: Activity,
    description: "Unified identities",
  },
  {
    label: "Pipeline Runs",
    to: "/pipeline-runs",
    icon: Workflow,
    description: "Operations",
  },
  {
    label: "Health",
    to: "/health",
    icon: HeartPulse,
    description: "Service status",
  },
  {
    label: "Metrics",
    to: "/metrics",
    icon: BarChart3,
    description: "Analytics",
  },
  {
    label: "Admin",
    to: "/admin",
    icon: Shield,
    description: "Diagnostics",
  },
];

export function Sidebar() {
  return (
    <aside className="hidden w-72 shrink-0 border-r border-border bg-sidebar px-4 py-6 lg:block">
      <div className="mb-8 px-3">
        <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">
          Dev Profile Unifier
        </p>
        <h1 className="mt-2 text-2xl font-semibold text-sidebar-foreground">
          Control Center
        </h1>
      </div>

      <nav className="space-y-2">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              cn(
                "group flex items-center justify-between rounded-lg border border-transparent px-3 py-2.5 transition",
                isActive
                  ? "border-sidebar-border bg-sidebar-accent text-sidebar-accent-foreground"
                  : "text-muted-foreground hover:border-border hover:bg-muted hover:text-foreground",
              )
            }
          >
            <span className="flex items-center gap-2 text-sm font-medium">
              <item.icon className="size-4" />
              {item.label}
            </span>
            <span className="text-xs opacity-75">{item.description}</span>
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}
