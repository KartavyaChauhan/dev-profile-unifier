import { Outlet } from "react-router-dom";

import { Sidebar } from "../components/navigation/sidebar";
import { TopNav } from "../components/navigation/top-nav";

export function DashboardLayout() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="flex min-h-screen">
        <Sidebar />
        <div className="flex min-h-screen min-w-0 flex-1 flex-col">
          <TopNav />
          <main className="flex-1 px-4 py-6 lg:px-8">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  );
}
