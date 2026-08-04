import React, { useState, useEffect, useRef, useCallback } from "react";
import axios from "axios";
import { toast } from "sonner";
import {
  Bot,
  Save,
  Wifi,
  WifiOff,
  Upload,
  RefreshCw,
  Eye,
  EyeOff,
  CheckCircle2,
  Loader2,
  Camera,
  User,
  Key,
  Sparkles,
  Info,
  Zap,
  Users,
  MessageSquareCode,
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Debounce helper
const useDebounce = (value, delay = 800) => {
  const [debouncedValue, setDebouncedValue] = useState(value);
  useEffect(() => {
    const handler = setTimeout(() => setDebouncedValue(value), delay);
    return () => clearTimeout(handler);
  }, [value, delay]);
  return debouncedValue;
};

const BotManagement = () => {
  const [config, setConfig] = useState({
    bot_token: "",
    bot_name: "",
    bot_username: "",
    bot_description: "",
    bot_short_description: "",
    bot_image: "",
  });
  const [hasStoredToken, setHasStoredToken] = useState(false);
  const [maskedToken, setMaskedToken] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [uploadingImage, setUploadingImage] = useState(false);
  const [showToken, setShowToken] = useState(false);
  const [status, setStatus] = useState({ connected: false, message: "جاري التحقق..." });
  const [botInfo, setBotInfo] = useState(null);
  const [autoFetching, setAutoFetching] = useState(false);
  const fileInputRef = useRef(null);
  const lastAutoFetchedToken = useRef("");

  const debouncedToken = useDebounce(config.bot_token, 900);

  // Load config on mount
  useEffect(() => {
    loadConfig();
  }, []);

  // Auto-fetch bot info when a valid token is typed (debounced)
  useEffect(() => {
    if (
      debouncedToken &&
      debouncedToken.length >= 20 &&
      debouncedToken.includes(":") &&
      debouncedToken !== lastAutoFetchedToken.current
    ) {
      lastAutoFetchedToken.current = debouncedToken;
      autoFetchBotInfo(debouncedToken);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debouncedToken]);

  const loadConfig = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/bot/config`);
      if (response.data.success) {
        const data = response.data.data;
        // Token is not sent by backend (security). Use `has_token` and `bot_token_masked`.
        setConfig({
          bot_token: "",
          bot_name: data.bot_name || "",
          bot_username: data.bot_username || "",
          bot_description: data.bot_description || "",
          bot_short_description: data.bot_short_description || "",
          bot_image: data.bot_image || "",
        });
        setHasStoredToken(!!data.has_token);
        setMaskedToken(data.bot_token_masked || "");
        if (data.has_token) {
          // Check status silently
          checkStatus();
        }
      }
    } catch (error) {
      toast.error("فشل تحميل الإعدادات");
    } finally {
      setLoading(false);
    }
  };

  const checkStatus = async () => {
    try {
      const response = await axios.get(`${API}/bot/status`);
      if (response.data.success) {
        setStatus(response.data.data);
        if (response.data.data.bot_info) {
          setBotInfo(response.data.data.bot_info);
        }
      }
    } catch (error) {
      setStatus({ connected: false, message: "خطأ في الاتصال" });
    }
  };

  const autoFetchBotInfo = async (token) => {
    setAutoFetching(true);
    try {
      const response = await axios.post(`${API}/bot/test-token`, {
        bot_token: token,
      });

      if (response.data.success) {
        const data = response.data.data;
        setBotInfo(data);
        setStatus({ connected: true, message: "متصل", bot_info: data });

        // Auto-fill form fields from Telegram
        setConfig((prev) => ({
          ...prev,
          bot_name: data.name || prev.bot_name,
          bot_username: data.username || prev.bot_username,
          bot_description: data.description || prev.bot_description,
          bot_short_description: data.short_description || prev.bot_short_description,
          bot_image: data.avatar || prev.bot_image,
        }));

        toast.success("✨ تم جلب بيانات البوت تلقائيًا من Telegram");
      } else {
        setStatus({ connected: false, message: response.data.message });
        setBotInfo(null);
      }
    } catch (error) {
      setStatus({ connected: false, message: "خطأ في الاتصال" });
    } finally {
      setAutoFetching(false);
    }
  };

  const handleInputChange = (field, value) => {
    setConfig((prev) => ({ ...prev, [field]: value }));
  };

  const testToken = async () => {
    if (!config.bot_token) {
      toast.error("الرجاء إدخال Bot Token أولاً");
      return;
    }
    setTesting(true);
    lastAutoFetchedToken.current = ""; // force re-fetch
    await autoFetchBotInfo(config.bot_token);
    setTesting(false);
  };

  const saveChanges = async () => {
    if (!config.bot_token && !hasStoredToken) {
      toast.error("Bot Token مطلوب");
      return;
    }
    if (config.bot_name && config.bot_name.length > 64) {
      toast.error("اسم البوت يجب ألا يتجاوز 64 حرف");
      return;
    }

    setSaving(true);
    try {
      const payload = {
        bot_name: config.bot_name || null,
        bot_description: config.bot_description || null,
        bot_short_description: config.bot_short_description || null,
        bot_image: config.bot_image || null,
      };
      // Only send bot_token if user typed a new one; otherwise backend uses stored token
      if (config.bot_token) payload.bot_token = config.bot_token;

      const response = await axios.post(`${API}/bot/config`, payload);

      if (response.data.success) {
        toast.success(response.data.message);
        // Reload masked token / has_token after save
        await loadConfig();

        const failed = (response.data.sync_results || []).filter((r) => !r.success);
        failed.forEach((f) => {
          toast.warning(`تحذير في تحديث ${f.field}: ${f.error}`);
        });

        await checkStatus();
      }
    } catch (error) {
      toast.error("فشل الحفظ: " + (error.response?.data?.detail || error.message));
    } finally {
      setSaving(false);
    }
  };

  const syncFromTelegram = async () => {
    setSyncing(true);
    try {
      const response = await axios.post(`${API}/bot/sync-from-telegram`);
      if (response.data.success) {
        toast.success(response.data.message);
        const data = response.data.data;
        setConfig({
          bot_token: "",
          bot_name: data.bot_name || "",
          bot_username: data.bot_username || "",
          bot_description: data.bot_description || "",
          bot_short_description: data.bot_short_description || "",
          bot_image: data.bot_image || "",
        });
        await checkStatus();
        await loadConfig(); // refresh masked token state
      }
    } catch (error) {
      toast.error("فشل الجلب: " + (error.response?.data?.detail || error.message));
    } finally {
      setSyncing(false);
    }
  };

  const handleImageUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    setUploadingImage(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await axios.post(`${API}/bot/upload-image`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      if (response.data.success) {
        toast.success(response.data.message);
        setConfig((prev) => ({ ...prev, bot_image: response.data.data.image }));
      }
    } catch (error) {
      toast.error("فشل رفع الصورة: " + (error.response?.data?.detail || error.message));
    } finally {
      setUploadingImage(false);
      // Reset input so same file can be re-uploaded
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center min-h-screen">
        <div className="text-center">
          <Loader2 className="w-12 h-12 text-cyan-400 animate-spin mx-auto mb-4" />
          <p className="text-slate-300">جاري تحميل الإعدادات...</p>
        </div>
      </div>
    );
  }

  return (
    <div
      className="flex-1 min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 py-8 px-6"
      dir="rtl"
    >
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-8 flex items-start justify-between flex-wrap gap-4">
          <div>
            <h1 className="text-3xl font-bold bg-gradient-to-r from-cyan-400 via-blue-400 to-purple-400 bg-clip-text text-transparent">
              إدارة البوت
            </h1>
            <p className="text-slate-400 text-sm mt-2">
              تحكم كامل ببوت Telegram - تعديل الاسم، الوصف، الصورة والمزيد
            </p>
          </div>

          {/* Status Badge */}
          <div
            className={`flex items-center gap-2 px-4 py-2 rounded-full border ${
              status.connected
                ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400"
                : "bg-red-500/10 border-red-500/30 text-red-400"
            }`}
            data-testid="bot-status-badge"
          >
            {status.connected ? <Wifi className="w-4 h-4" /> : <WifiOff className="w-4 h-4" />}
            <span className="text-sm font-medium">
              {status.connected ? "البوت متصل" : "غير متصل"}
            </span>
            {autoFetching && <Loader2 className="w-3 h-3 animate-spin" />}
          </div>
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          {/* LEFT: Avatar + Info Card */}
          <div className="lg:col-span-1 space-y-6">
            {/* Bot Avatar Card */}
            <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/40 border border-slate-700/50 backdrop-blur">
              <div className="flex flex-col items-center">
                {/* Circular Avatar */}
                <div className="relative group mb-4">
                  <div
                    className={`w-40 h-40 rounded-full overflow-hidden border-4 shadow-2xl transition-all ${
                      status.connected
                        ? "border-cyan-500/50 shadow-cyan-500/25"
                        : "border-slate-700"
                    }`}
                  >
                    {config.bot_image ? (
                      <img
                        src={config.bot_image}
                        alt="Bot Avatar"
                        className="w-full h-full object-cover"
                        data-testid="bot-avatar-image"
                      />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center bg-gradient-to-br from-slate-800 to-slate-900">
                        <Bot className="w-20 h-20 text-slate-600" />
                      </div>
                    )}
                  </div>

                  {/* Live status dot */}
                  {status.connected && (
                    <div className="absolute bottom-2 right-2 w-6 h-6 rounded-full bg-emerald-500 border-4 border-slate-900 flex items-center justify-center">
                      <div className="w-2 h-2 rounded-full bg-white animate-pulse"></div>
                    </div>
                  )}

                  {/* Upload overlay */}
                  <button
                    onClick={() => fileInputRef.current?.click()}
                    disabled={uploadingImage}
                    className="absolute inset-0 flex items-center justify-center rounded-full bg-black/60 opacity-0 group-hover:opacity-100 transition-opacity disabled:opacity-50"
                    data-testid="upload-image-btn"
                  >
                    {uploadingImage ? (
                      <Loader2 className="w-8 h-8 text-white animate-spin" />
                    ) : (
                      <Camera className="w-8 h-8 text-white" />
                    )}
                  </button>
                </div>

                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={handleImageUpload}
                  accept="image/*"
                  className="hidden"
                  data-testid="bot-image-input"
                />

                {/* Bot Name + Username */}
                <div className="text-center">
                  <h2 className="text-xl font-bold text-white" data-testid="displayed-bot-name">
                    {config.bot_name || botInfo?.first_name || "لم يُحدد"}
                  </h2>
                  {config.bot_username && (
                    <p
                      className="text-cyan-400 text-sm mt-1 font-mono"
                      dir="ltr"
                      data-testid="displayed-bot-username"
                    >
                      @{config.bot_username}
                    </p>
                  )}
                </div>

                <button
                  onClick={() => fileInputRef.current?.click()}
                  disabled={uploadingImage}
                  className="mt-4 w-full flex items-center justify-center gap-2 px-4 py-2 rounded-xl bg-slate-800/50 hover:bg-slate-800 border border-slate-700 text-slate-300 text-sm transition-all"
                >
                  <Upload className="w-4 h-4" />
                  <span>تغيير الصورة</span>
                </button>
              </div>
            </div>

            {/* Bot Info Details */}
            {botInfo && (
              <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/40 border border-slate-700/50 backdrop-blur space-y-3">
                <h3 className="text-white font-semibold mb-3 flex items-center gap-2">
                  <Info className="w-4 h-4 text-cyan-400" />
                  معلومات البوت
                </h3>

                <InfoRow
                  icon={<Sparkles className="w-4 h-4 text-amber-400" />}
                  label="Bot ID"
                  value={botInfo.id?.toString()}
                  testId="info-bot-id"
                  mono
                />
                <InfoRow
                  icon={<User className="w-4 h-4 text-purple-400" />}
                  label="Username"
                  value={botInfo.username ? `@${botInfo.username}` : "-"}
                  testId="info-bot-username"
                  mono
                />
                <InfoRow
                  icon={<Users className="w-4 h-4 text-emerald-400" />}
                  label="ينضم لمجموعات"
                  value={botInfo.can_join_groups ? "نعم" : "لا"}
                  testId="info-can-join"
                />
                <InfoRow
                  icon={<MessageSquareCode className="w-4 h-4 text-blue-400" />}
                  label="يقرأ الرسائل"
                  value={botInfo.can_read_all_group_messages ? "نعم" : "لا"}
                  testId="info-can-read"
                />
                <InfoRow
                  icon={<Zap className="w-4 h-4 text-yellow-400" />}
                  label="Inline Queries"
                  value={botInfo.supports_inline_queries ? "نعم" : "لا"}
                  testId="info-inline"
                />
              </div>
            )}
          </div>

          {/* RIGHT: Form */}
          <div className="lg:col-span-2 space-y-6">
            {/* Bot Token */}
            <Card
              title="Bot Token"
              icon={<Key className="w-4 h-4 text-red-400" />}
              required
            >
              <div className="flex gap-2 flex-wrap">
                <div className="relative flex-1 min-w-[240px]">
                  <input
                    type={showToken ? "text" : "password"}
                    value={config.bot_token || ""}
                    onChange={(e) => handleInputChange("bot_token", e.target.value)}
                    placeholder={
                      hasStoredToken
                        ? `Token محفوظ: ${maskedToken} — اترك فارغاً للاحتفاظ به`
                        : "1234567890:ABCdefGHI..."
                    }
                    className="w-full px-4 py-3 pr-12 rounded-xl bg-slate-800/50 border border-slate-700 text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500/50 focus:ring-2 focus:ring-cyan-500/20 font-mono text-sm"
                    dir="ltr"
                    data-testid="bot-token-input"
                  />
                  <button
                    type="button"
                    onClick={() => setShowToken(!showToken)}
                    className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
                    data-testid="toggle-token-visibility"
                  >
                    {showToken ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                  {autoFetching && (
                    <div className="absolute right-3 top-1/2 -translate-y-1/2 text-cyan-400">
                      <Loader2 className="w-4 h-4 animate-spin" />
                    </div>
                  )}
                </div>
                <button
                  onClick={testToken}
                  disabled={testing || (!config.bot_token && !hasStoredToken)}
                  className="px-5 py-3 rounded-xl bg-purple-500/10 hover:bg-purple-500/20 border border-purple-500/30 text-purple-300 transition-all disabled:opacity-50 flex items-center gap-2 whitespace-nowrap font-medium"
                  data-testid="test-token-btn"
                >
                  {testing ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <CheckCircle2 className="w-4 h-4" />
                  )}
                  <span>اختبار</span>
                </button>
              </div>
              <p className="text-xs text-slate-500 mt-2">
                {hasStoredToken ? (
                  <>
                    🔒 يوجد Token محفوظ ومُشفَّر. أدخل واحداً جديداً فقط لاستبداله •{" "}
                  </>
                ) : (
                  <>✨ يتم جلب بيانات البوت تلقائيًا عند إدخال Token صحيح • </>
                )}
                <a
                  href="https://t.me/BotFather"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-cyan-400 hover:underline"
                >
                  احصل على Token من BotFather
                </a>
              </p>
            </Card>

            {/* Bot Name */}
            <Card title="اسم البوت" icon={<User className="w-4 h-4 text-cyan-400" />}>
              <input
                type="text"
                value={config.bot_name || ""}
                onChange={(e) => handleInputChange("bot_name", e.target.value)}
                placeholder="اسم البوت الظاهر للمستخدمين"
                maxLength={64}
                className="w-full px-4 py-3 rounded-xl bg-slate-800/50 border border-slate-700 text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500/50 focus:ring-2 focus:ring-cyan-500/20"
                data-testid="bot-name-input"
              />
              <div className="flex justify-between mt-2">
                <p className="text-xs text-slate-500">حد Telegram الأقصى 64 حرف</p>
                <p className="text-xs text-slate-500">
                  {(config.bot_name || "").length}/64
                </p>
              </div>
            </Card>

            {/* Short Description */}
            <Card
              title="الوصف القصير"
              icon={<MessageSquareCode className="w-4 h-4 text-emerald-400" />}
              hint="يظهر في ملف البوت وقائمة المحادثات"
            >
              <textarea
                value={config.bot_short_description || ""}
                onChange={(e) => handleInputChange("bot_short_description", e.target.value)}
                placeholder="وصف قصير جذاب عن البوت..."
                maxLength={120}
                rows={2}
                className="w-full px-4 py-3 rounded-xl bg-slate-800/50 border border-slate-700 text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500/50 focus:ring-2 focus:ring-cyan-500/20 resize-none"
                data-testid="bot-short-description-input"
              />
              <p className="text-xs text-slate-500 mt-2 text-left">
                {(config.bot_short_description || "").length}/120
              </p>
            </Card>

            {/* Long Description */}
            <Card
              title="الوصف التفصيلي"
              icon={<Info className="w-4 h-4 text-blue-400" />}
              hint="يظهر عند فتح البوت لأول مرة"
            >
              <textarea
                value={config.bot_description || ""}
                onChange={(e) => handleInputChange("bot_description", e.target.value)}
                placeholder="وصف تفصيلي كامل عن البوت وميزاته..."
                maxLength={512}
                rows={5}
                className="w-full px-4 py-3 rounded-xl bg-slate-800/50 border border-slate-700 text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500/50 focus:ring-2 focus:ring-cyan-500/20 resize-none"
                data-testid="bot-description-input"
              />
              <p className="text-xs text-slate-500 mt-2 text-left">
                {(config.bot_description || "").length}/512
              </p>
            </Card>

            {/* Action Buttons */}
            <div className="flex gap-3 flex-wrap sticky bottom-4 z-10">
              <button
                onClick={saveChanges}
                disabled={saving || (!config.bot_token && !hasStoredToken)}
                className="flex-1 min-w-[220px] flex items-center justify-center gap-2 px-6 py-3.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-600 hover:to-blue-700 text-white font-semibold shadow-lg shadow-cyan-500/25 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                data-testid="save-changes-btn"
              >
                {saving ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    <span>جاري التحديث...</span>
                  </>
                ) : (
                  <>
                    <Save className="w-5 h-5" />
                    <span>تحديث</span>
                  </>
                )}
              </button>

              <button
                onClick={syncFromTelegram}
                disabled={syncing || !config.bot_token}
                className="flex items-center gap-2 px-5 py-3.5 rounded-xl bg-slate-800/70 hover:bg-slate-800 border border-slate-700 text-white transition-all disabled:opacity-50"
                data-testid="sync-btn"
              >
                {syncing ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <RefreshCw className="w-5 h-5" />
                )}
                <span>جلب من Telegram</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

// Reusable Components
const Card = ({ title, icon, children, required, hint }) => (
  <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/40 border border-slate-700/50 backdrop-blur">
    <label className="flex items-center gap-2 text-white font-semibold mb-3">
      {icon}
      <span>{title}</span>
      {required && <span className="text-red-400">*</span>}
      {hint && <span className="text-xs text-slate-500 mr-auto">{hint}</span>}
    </label>
    {children}
  </div>
);

const InfoRow = ({ icon, label, value, testId, mono }) => (
  <div className="flex items-center justify-between p-2 rounded-lg hover:bg-slate-800/30 transition-colors">
    <div className="flex items-center gap-2 text-slate-400 text-sm">
      {icon}
      <span>{label}</span>
    </div>
    <span
      className={`text-white text-sm ${mono ? "font-mono" : ""}`}
      dir={mono ? "ltr" : "rtl"}
      data-testid={testId}
    >
      {value || "-"}
    </span>
  </div>
);

export default BotManagement;
