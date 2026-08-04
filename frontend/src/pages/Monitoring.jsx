import React, { useState, useEffect } from "react";
import axios from "axios";
import { toast } from "sonner";
import {
  Activity,
  Play,
  Square,
  RotateCw,
  HardDrive,
  Cpu,
  Download,
  Loader2,
  CheckCircle2,
  XCircle,
  Trash2,
  Users,
  TrendingUp,
  Clock,
  RefreshCcw,
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Configure axios with a reasonable timeout to prevent hanging requests
const monitoringApi = axios.create({
  baseURL: API,
  timeout: 15000,
});

const Monitoring = () => {
  const [systemInfo, setSystemInfo] = useState(null);
  const [history, setHistory] = useState({ downloads: [], stats: {} });
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [actionLoading, setActionLoading] = useState({});
  const [cleaningUp, setCleaningUp] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);

  const fetchAll = async (showRefresh = false) => {
    if (showRefresh) setRefreshing(true);
    try {
      const sysRes = await monitoringApi.get(`/monitoring/system`);
      if (sysRes.data.success) setSystemInfo(sysRes.data.data);

      const histRes = await monitoringApi.get(`/monitoring/downloads/history?limit=15`);
      if (histRes.data.success) setHistory(histRes.data.data);
    } catch (error) {
      console.error("Monitoring fetch error:", error);
      if (showRefresh) toast.error("فشل تحميل البيانات");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    let mounted = true;

    (async () => {
      try {
        const sysRes = await monitoringApi.get(`/monitoring/system`);
        if (mounted && sysRes.data?.success) setSystemInfo(sysRes.data.data);

        const histRes = await monitoringApi.get(`/monitoring/downloads/history?limit=15`);
        if (mounted && histRes.data?.success) setHistory(histRes.data.data);
      } catch (err) {
        console.error("Monitoring fetch error:", err);
      } finally {
        if (mounted) setLoading(false);
      }
    })();

    return () => {
      mounted = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Auto-refresh every 10 seconds
  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(() => fetchAll(false), 10000);
    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoRefresh]);

  const controlService = async (service, action) => {
    setActionLoading((prev) => ({ ...prev, [`${service}-${action}`]: true }));
    try {
      const response = await monitoringApi.post(`/monitoring/services/${service}/${action}`);
      if (response.data.success) {
        toast.success(response.data.message);
        setTimeout(() => fetchAll(true), 1500);
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || "فشل تنفيذ الإجراء");
    } finally {
      setActionLoading((prev) => ({ ...prev, [`${service}-${action}`]: false }));
    }
  };

  const forceCleanup = async () => {
    setCleaningUp(true);
    try {
      const response = await monitoringApi.post(`/monitoring/cleanup`);
      if (response.data.success) {
        toast.success(response.data.message);
        await fetchAll(true);
      }
    } catch (error) {
      toast.error("فشل التنظيف");
    } finally {
      setCleaningUp(false);
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center min-h-screen">
        <div className="text-center">
          <Loader2 className="w-12 h-12 text-cyan-400 animate-spin mx-auto mb-4" />
          <p className="text-slate-300">جاري تحميل حالة النظام...</p>
        </div>
      </div>
    );
  }

  const services = systemInfo?.services || [];
  const disk = systemInfo?.disk || {};
  const memory = systemInfo?.memory || {};
  const tempFiles = systemInfo?.temp_files || { active_downloads: 0, total_size_mb: 0, sessions: [] };
  const stats = history.stats || {};

  return (
    <div
      className="flex-1 min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 py-8 px-6"
      dir="rtl"
      data-testid="monitoring-page"
    >
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8 flex items-start justify-between flex-wrap gap-4">
          <div>
            <h1 className="text-3xl font-bold bg-gradient-to-r from-emerald-400 via-cyan-400 to-blue-400 bg-clip-text text-transparent">
              مراقبة النظام
            </h1>
            <p className="text-slate-400 text-sm mt-2">
              متابعة حالة السيرفر والخدمات والتنزيلات النشطة في الوقت الحقيقي
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setAutoRefresh(!autoRefresh)}
              className={`flex items-center gap-2 px-3 py-2 rounded-xl border transition-all text-sm ${
                autoRefresh
                  ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400"
                  : "bg-slate-800/50 border-slate-700 text-slate-400"
              }`}
              data-testid="toggle-auto-refresh"
            >
              <RefreshCcw className={`w-4 h-4 ${autoRefresh ? "animate-spin-slow" : ""}`} />
              <span>تحديث تلقائي</span>
            </button>
            <button
              onClick={() => fetchAll(true)}
              disabled={refreshing}
              className="flex items-center gap-2 px-3 py-2 rounded-xl bg-slate-800/50 hover:bg-slate-800 border border-slate-700 text-slate-300 transition-all text-sm"
              data-testid="refresh-btn"
            >
              {refreshing ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <RotateCw className="w-4 h-4" />
              )}
              <span>تحديث</span>
            </button>
          </div>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <StatCard
            icon={<Users className="w-5 h-5" />}
            label="المستخدمون"
            value={stats.total_users || 0}
            color="cyan"
            testId="stat-users"
          />
          <StatCard
            icon={<Download className="w-5 h-5" />}
            label="إجمالي التنزيلات"
            value={stats.total || 0}
            color="blue"
            testId="stat-total-downloads"
          />
          <StatCard
            icon={<CheckCircle2 className="w-5 h-5" />}
            label="مكتملة"
            value={stats.completed || 0}
            color="emerald"
            testId="stat-completed"
          />
          <StatCard
            icon={<Activity className="w-5 h-5" />}
            label="تنزيلات نشطة"
            value={tempFiles.active_downloads || 0}
            color="amber"
            testId="stat-active"
          />
        </div>

        <div className="grid lg:grid-cols-2 gap-6 mb-6">
          {/* Services Panel */}
          <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/40 border border-slate-700/50 backdrop-blur">
            <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
              <Activity className="w-5 h-5 text-cyan-400" />
              الخدمات
            </h3>
            <div className="space-y-2" data-testid="services-list">
              {services.length === 0 ? (
                <p className="text-slate-500 text-sm">لا توجد بيانات</p>
              ) : (
                services.map((service) => (
                  <ServiceRow
                    key={service.name}
                    service={service}
                    onAction={controlService}
                    loading={actionLoading}
                  />
                ))
              )}
            </div>
          </div>

          {/* Resources Panel */}
          <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/40 border border-slate-700/50 backdrop-blur">
            <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
              <Cpu className="w-5 h-5 text-purple-400" />
              موارد النظام
            </h3>

            <ResourceBar
              icon={<Cpu className="w-4 h-4 text-purple-400" />}
              label="الذاكرة"
              used={memory.used_mb}
              total={memory.total_mb}
              unit="MB"
              percent={memory.percent_used}
              color="purple"
              testId="resource-memory"
            />
            <ResourceBar
              icon={<HardDrive className="w-4 h-4 text-blue-400" />}
              label="التخزين"
              used={disk.used_gb}
              total={disk.total_gb}
              unit="GB"
              percent={disk.percent_used}
              color="blue"
              testId="resource-disk"
            />

            <div className="mt-4 p-3 rounded-xl bg-slate-800/30 border border-slate-700/30">
              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-400">حجم الملفات المؤقتة</span>
                <span className="text-white font-mono" data-testid="temp-total-size">
                  {tempFiles.total_size_mb} MB
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Active Downloads */}
        <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/40 border border-slate-700/50 backdrop-blur mb-6">
          <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
            <h3 className="text-white font-semibold flex items-center gap-2">
              <Download className="w-5 h-5 text-amber-400" />
              التنزيلات النشطة
            </h3>
            <button
              onClick={forceCleanup}
              disabled={cleaningUp || tempFiles.active_downloads === 0}
              className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-red-500/10 hover:bg-red-500/20 border border-red-500/30 text-red-300 text-sm transition-all disabled:opacity-50"
              data-testid="force-cleanup-btn"
            >
              {cleaningUp ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Trash2 className="w-4 h-4" />
              )}
              <span>تنظيف قسري</span>
            </button>
          </div>

          {tempFiles.sessions.length === 0 ? (
            <p className="text-slate-500 text-sm text-center py-6" data-testid="no-active-downloads">
              لا توجد تنزيلات نشطة حاليًا
            </p>
          ) : (
            <div className="space-y-2" data-testid="active-downloads-list">
              {tempFiles.sessions.map((session, idx) => (
                <div
                  key={idx}
                  className="flex items-center justify-between p-3 rounded-xl bg-slate-800/30 border border-slate-700/30"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-amber-500/10 flex items-center justify-center">
                      <Download className="w-5 h-5 text-amber-400" />
                    </div>
                    <div>
                      <p className="text-white text-sm font-mono" dir="ltr">
                        User: {session.user_id}
                      </p>
                      <p className="text-slate-500 text-xs">
                        {session.files.length} ملف
                      </p>
                    </div>
                  </div>
                  <span className="text-slate-300 text-sm font-mono">
                    {session.size_mb} MB
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Downloads History */}
        <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/40 border border-slate-700/50 backdrop-blur">
          <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
            <Clock className="w-5 h-5 text-blue-400" />
            آخر التنزيلات
          </h3>

          {history.downloads.length === 0 ? (
            <p className="text-slate-500 text-sm text-center py-6">
              لا يوجد سجل تنزيلات بعد
            </p>
          ) : (
            <div className="space-y-2" data-testid="downloads-history-list">
              {history.downloads.slice(0, 10).map((dl) => (
                <div
                  key={dl.id}
                  className="flex items-center justify-between p-3 rounded-xl bg-slate-800/30 border border-slate-700/30 hover:bg-slate-800/50 transition-colors"
                >
                  <div className="flex items-center gap-3 min-w-0 flex-1">
                    <StatusBadge status={dl.status} />
                    <div className="min-w-0 flex-1">
                      <p className="text-white text-sm truncate">{dl.title}</p>
                      <p className="text-slate-500 text-xs">
                        {dl.platform} • {dl.download_type === "video" ? "🎬" : "🎵"} {dl.quality || ""}
                      </p>
                    </div>
                  </div>
                  <span className="text-slate-400 text-xs whitespace-nowrap">
                    {new Date(dl.created_at).toLocaleString("ar")}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

// ==================== Helper Components ====================

const StatCard = ({ icon, label, value, color, testId }) => {
  const colors = {
    cyan: "from-cyan-500/10 to-cyan-500/5 border-cyan-500/30 text-cyan-400",
    blue: "from-blue-500/10 to-blue-500/5 border-blue-500/30 text-blue-400",
    emerald: "from-emerald-500/10 to-emerald-500/5 border-emerald-500/30 text-emerald-400",
    amber: "from-amber-500/10 to-amber-500/5 border-amber-500/30 text-amber-400",
  };

  return (
    <div
      className={`p-4 rounded-2xl bg-gradient-to-br ${colors[color]} border backdrop-blur`}
      data-testid={testId}
    >
      <div className="flex items-center justify-between mb-2">
        {icon}
        <TrendingUp className="w-3 h-3 opacity-50" />
      </div>
      <p className="text-2xl font-bold text-white">{value}</p>
      <p className="text-xs text-slate-400 mt-1">{label}</p>
    </div>
  );
};

const ServiceRow = ({ service, onAction, loading }) => {
  const isControllable = ["backend", "frontend", "mongodb"].includes(service.name);

  return (
    <div
      className="flex items-center justify-between p-3 rounded-xl bg-slate-800/30 border border-slate-700/30"
      data-testid={`service-${service.name}`}
    >
      <div className="flex items-center gap-3">
        <div
          className={`w-2.5 h-2.5 rounded-full ${
            service.running ? "bg-emerald-500 shadow-lg shadow-emerald-500/50" : "bg-red-500"
          }`}
        />
        <div>
          <p className="text-white text-sm font-medium">{service.name}</p>
          <p className="text-slate-500 text-xs">{service.status}</p>
        </div>
      </div>

      {isControllable && (
        <div className="flex items-center gap-1">
          <button
            onClick={() => onAction(service.name, "restart")}
            disabled={loading[`${service.name}-restart`]}
            className="p-1.5 rounded-lg bg-blue-500/10 hover:bg-blue-500/20 border border-blue-500/30 text-blue-300 transition-all disabled:opacity-50"
            title="إعادة تشغيل"
            data-testid={`restart-${service.name}`}
          >
            {loading[`${service.name}-restart`] ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <RotateCw className="w-4 h-4" />
            )}
          </button>
          {service.running ? (
            service.name !== "backend" && (
              <button
                onClick={() => onAction(service.name, "stop")}
                disabled={loading[`${service.name}-stop`]}
                className="p-1.5 rounded-lg bg-red-500/10 hover:bg-red-500/20 border border-red-500/30 text-red-300 transition-all disabled:opacity-50"
                title="إيقاف"
                data-testid={`stop-${service.name}`}
              >
                {loading[`${service.name}-stop`] ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Square className="w-4 h-4" />
                )}
              </button>
            )
          ) : (
            <button
              onClick={() => onAction(service.name, "start")}
              disabled={loading[`${service.name}-start`]}
              className="p-1.5 rounded-lg bg-emerald-500/10 hover:bg-emerald-500/20 border border-emerald-500/30 text-emerald-300 transition-all disabled:opacity-50"
              title="تشغيل"
              data-testid={`start-${service.name}`}
            >
              {loading[`${service.name}-start`] ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Play className="w-4 h-4" />
              )}
            </button>
          )}
        </div>
      )}
    </div>
  );
};

const ResourceBar = ({ icon, label, used, total, unit, percent, color, testId }) => {
  const colors = {
    purple: "from-purple-500 to-pink-500",
    blue: "from-blue-500 to-cyan-500",
  };

  return (
    <div className="mb-4 last:mb-0" data-testid={testId}>
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2 text-sm text-slate-300">
          {icon}
          <span>{label}</span>
        </div>
        <span className="text-xs text-slate-400 font-mono">
          {used || 0} / {total || 0} {unit}
        </span>
      </div>
      <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
        <div
          className={`h-full bg-gradient-to-r ${colors[color]} transition-all`}
          style={{ width: `${percent || 0}%` }}
        />
      </div>
      <p className="text-xs text-slate-500 mt-1 text-left font-mono">
        {percent || 0}%
      </p>
    </div>
  );
};

const StatusBadge = ({ status }) => {
  const configs = {
    completed: { icon: CheckCircle2, color: "text-emerald-400 bg-emerald-500/10" },
    failed: { icon: XCircle, color: "text-red-400 bg-red-500/10" },
    downloading: { icon: Loader2, color: "text-cyan-400 bg-cyan-500/10 animate-spin" },
    processing: { icon: Loader2, color: "text-amber-400 bg-amber-500/10 animate-spin" },
    pending: { icon: Clock, color: "text-slate-400 bg-slate-500/10" },
  };
  const cfg = configs[status] || configs.pending;
  const Icon = cfg.icon;
  return (
    <div className={`p-1.5 rounded-lg ${cfg.color.split(" ")[1]}`}>
      <Icon className={`w-4 h-4 ${cfg.color.split(" ")[0]}`} />
    </div>
  );
};

export default Monitoring;
