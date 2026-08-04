import React from "react";
import { NavLink } from "react-router-dom";
import { Bot, Activity, Sparkles } from "lucide-react";

const Sidebar = () => {
  const links = [
    {
      to: "/bot-management",
      label: "إدارة البوت",
      icon: Bot,
      testId: "nav-bot-management",
    },
    {
      to: "/monitoring",
      label: "المراقبة",
      icon: Activity,
      testId: "nav-monitoring",
    },
  ];

  return (
    <aside
      className="w-64 min-h-screen bg-slate-950/80 backdrop-blur-xl border-l border-slate-800/50 flex flex-col"
      dir="rtl"
      data-testid="app-sidebar"
    >
      {/* Logo */}
      <div className="p-6 border-b border-slate-800/50">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/25">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-white font-bold text-lg leading-none">Bot Studio</h1>
            <p className="text-slate-500 text-xs mt-1">Telegram Dashboard</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-4 space-y-1">
        {links.map(({ to, label, icon: Icon, testId }) => (
          <NavLink
            key={to}
            to={to}
            data-testid={testId}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-3 rounded-xl transition-all ${
                isActive
                  ? "bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 shadow-lg shadow-cyan-500/5"
                  : "text-slate-400 hover:text-white hover:bg-slate-800/50 border border-transparent"
              }`
            }
          >
            <Icon className="w-5 h-5" />
            <span className="font-medium">{label}</span>
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      <div className="p-4 border-t border-slate-800/50">
        <div className="p-3 rounded-xl bg-gradient-to-br from-slate-900 to-slate-800/50 border border-slate-700/30">
          <p className="text-slate-400 text-xs leading-relaxed">
            💡 لوحة تحكم متكاملة لإدارة بوت تحميل الفيديو والصوت
          </p>
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;
