import React, { useState, useEffect, useRef } from "react";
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
  XCircle,
  Loader2,
  Camera,
  User,
  FileText,
  Key,
  MessageSquare,
  Sparkles,
  Activity,
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const BotManagement = () => {
  const [config, setConfig] = useState({
    bot_token: "",
    bot_name: "",
    bot_username: "",
    bot_description: "",
    bot_short_description: "",
    bot_image: "",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [uploadingImage, setUploadingImage] = useState(false);
  const [showToken, setShowToken] = useState(false);
  const [status, setStatus] = useState({ connected: false, message: "جاري التحقق..." });
  const [botInfo, setBotInfo] = useState(null);
  const fileInputRef = useRef(null);

  // Load config on mount
  useEffect(() => {
    loadConfig();
    checkStatus();
  }, []);

  const loadConfig = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/bot/config`);
      if (response.data.success) {
        setConfig(response.data.data);
      }
    } catch (error) {
      toast.error("فشل تحميل الإعدادات");
      console.error(error);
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

  const handleInputChange = (field, value) => {
    setConfig((prev) => ({ ...prev, [field]: value }));
  };

  const testToken = async () => {
    if (!config.bot_token) {
      toast.error("الرجاء إدخال Bot Token أولاً");
      return;
    }

    setTesting(true);
    try {
      const response = await axios.post(`${API}/bot/test-token`, {
        bot_token: config.bot_token,
      });

      if (response.data.success) {
        toast.success(response.data.message);
        setBotInfo(response.data.data);
        setStatus({ connected: true, message: "متصل", bot_info: response.data.data });
      } else {
        toast.error(response.data.message);
        setStatus({ connected: false, message: response.data.message });
      }
    } catch (error) {
      toast.error("فشل اختبار Token: " + (error.response?.data?.detail || error.message));
    } finally {
      setTesting(false);
    }
  };

  const saveChanges = async () => {
    if (!config.bot_token) {
      toast.error("Bot Token مطلوب");
      return;
    }

    setSaving(true);
    try {
      const response = await axios.post(`${API}/bot/config`, {
        bot_token: config.bot_token,
        bot_name: config.bot_name || null,
        bot_description: config.bot_description || null,
        bot_short_description: config.bot_short_description || null,
        bot_image: config.bot_image || null,
      });

      if (response.data.success) {
        toast.success(response.data.message);
        setConfig(response.data.data);

        // Check sync results
        const failed = (response.data.sync_results || []).filter((r) => !r.success);
        if (failed.length > 0) {
          failed.forEach((f) => {
            toast.warning(`تحذير في تحديث ${f.field}: ${f.error}`);
          });
        }

        // Refresh status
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
        setConfig(response.data.data);
        await checkStatus();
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
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 flex items-center justify-center">
        <div className="text-center">
          <Loader2 className="w-12 h-12 text-cyan-400 animate-spin mx-auto mb-4" />
          <p className="text-slate-300">جاري تحميل الإعدادات...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 py-8 px-4" dir="rtl">
      <div className="max-w-5xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/25">
                <Bot className="w-7 h-7 text-white" />
              </div>
              <div>
                <h1 className="text-3xl font-bold bg-gradient-to-r from-cyan-400 to-blue-400 bg-clip-text text-transparent">
                  Bot Management
                </h1>
                <p className="text-slate-400 text-sm mt-1">إدارة كاملة لبوت Telegram</p>
              </div>
            </div>

            {/* Status Badge */}
            <div
              className={`flex items-center gap-2 px-4 py-2 rounded-full border ${
                status.connected
                  ? "bg-green-500/10 border-green-500/30 text-green-400"
                  : "bg-red-500/10 border-red-500/30 text-red-400"
              }`}
              data-testid="bot-status-badge"
            >
              {status.connected ? (
                <>
                  <Wifi className="w-4 h-4" />
                  <span className="text-sm font-medium">متصل</span>
                </>
              ) : (
                <>
                  <WifiOff className="w-4 h-4" />
                  <span className="text-sm font-medium">غير متصل</span>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Bot Info Card */}
        {botInfo && (
          <div className="mb-6 p-5 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/50 border border-slate-700/50 backdrop-blur">
            <div className="flex items-center gap-4 flex-wrap">
              <div className="flex items-center gap-3">
                <Activity className="w-5 h-5 text-cyan-400" />
                <div>
                  <p className="text-xs text-slate-400">Bot ID</p>
                  <p className="text-white font-mono">{botInfo.id}</p>
                </div>
              </div>
              <div className="h-8 w-px bg-slate-700"></div>
              <div className="flex items-center gap-3">
                <User className="w-5 h-5 text-purple-400" />
                <div>
                  <p className="text-xs text-slate-400">Username</p>
                  <p className="text-white font-mono">@{botInfo.username}</p>
                </div>
              </div>
              <div className="h-8 w-px bg-slate-700"></div>
              <div className="flex items-center gap-3">
                <Sparkles className="w-5 h-5 text-amber-400" />
                <div>
                  <p className="text-xs text-slate-400">Name</p>
                  <p className="text-white">{botInfo.first_name}</p>
                </div>
              </div>
            </div>
          </div>
        )}

        <div className="grid md:grid-cols-3 gap-6">
          {/* Left: Profile Image */}
          <div className="md:col-span-1">
            <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/50 border border-slate-700/50 backdrop-blur sticky top-8">
              <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                <Camera className="w-5 h-5 text-cyan-400" />
                Bot Image
              </h3>

              <div className="relative group">
                <div className="aspect-square rounded-2xl overflow-hidden bg-slate-800 border-2 border-slate-700 mb-4">
                  {config.bot_image ? (
                    <img
                      src={config.bot_image}
                      alt="Bot Profile"
                      className="w-full h-full object-cover"
                      data-testid="bot-profile-image"
                    />
                  ) : (
                    <div className="w-full h-full flex items-center justify-center bg-gradient-to-br from-slate-800 to-slate-900">
                      <Bot className="w-24 h-24 text-slate-600" />
                    </div>
                  )}
                </div>

                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={handleImageUpload}
                  accept="image/*"
                  className="hidden"
                  data-testid="bot-image-input"
                />

                <button
                  onClick={() => fileInputRef.current?.click()}
                  disabled={uploadingImage}
                  className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-cyan-500/10 hover:bg-cyan-500/20 border border-cyan-500/30 text-cyan-400 transition-all disabled:opacity-50"
                  data-testid="upload-image-btn"
                >
                  {uploadingImage ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      <span>جاري الرفع...</span>
                    </>
                  ) : (
                    <>
                      <Upload className="w-4 h-4" />
                      <span>رفع صورة</span>
                    </>
                  )}
                </button>
              </div>

              <div className="mt-4 p-3 rounded-lg bg-amber-500/10 border border-amber-500/20">
                <p className="text-xs text-amber-300 leading-relaxed">
                  <strong>ملاحظة:</strong> صورة البوت الرسمية في Telegram تتم عبر @BotFather. هذه الصورة تُعرض في Dashboard فقط.
                </p>
              </div>
            </div>
          </div>

          {/* Right: Form */}
          <div className="md:col-span-2 space-y-6">
            {/* Bot Token */}
            <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/50 border border-slate-700/50 backdrop-blur">
              <label className="flex items-center gap-2 text-white font-semibold mb-3">
                <Key className="w-4 h-4 text-red-400" />
                Bot Token
                <span className="text-red-400">*</span>
              </label>
              <div className="flex gap-2">
                <div className="relative flex-1">
                  <input
                    type={showToken ? "text" : "password"}
                    value={config.bot_token || ""}
                    onChange={(e) => handleInputChange("bot_token", e.target.value)}
                    placeholder="1234567890:ABCdefGHI..."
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
                </div>
                <button
                  onClick={testToken}
                  disabled={testing || !config.bot_token}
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
                احصل على Token من{" "}
                <a
                  href="https://t.me/BotFather"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-cyan-400 hover:underline"
                >
                  @BotFather
                </a>
              </p>
            </div>

            {/* Bot Name & Username */}
            <div className="grid md:grid-cols-2 gap-4">
              <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/50 border border-slate-700/50 backdrop-blur">
                <label className="flex items-center gap-2 text-white font-semibold mb-3">
                  <User className="w-4 h-4 text-cyan-400" />
                  Bot Name
                </label>
                <input
                  type="text"
                  value={config.bot_name || ""}
                  onChange={(e) => handleInputChange("bot_name", e.target.value)}
                  placeholder="اسم البوت"
                  maxLength={64}
                  className="w-full px-4 py-3 rounded-xl bg-slate-800/50 border border-slate-700 text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500/50 focus:ring-2 focus:ring-cyan-500/20"
                  data-testid="bot-name-input"
                />
                <p className="text-xs text-slate-500 mt-2">
                  {(config.bot_name || "").length}/64 حرف
                </p>
              </div>

              <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/50 border border-slate-700/50 backdrop-blur">
                <label className="flex items-center gap-2 text-white font-semibold mb-3">
                  <User className="w-4 h-4 text-purple-400" />
                  Bot Username
                  <span className="text-xs text-slate-500 mr-auto">(للعرض فقط)</span>
                </label>
                <input
                  type="text"
                  value={config.bot_username ? `@${config.bot_username}` : ""}
                  disabled
                  placeholder="@your_bot"
                  className="w-full px-4 py-3 rounded-xl bg-slate-800/30 border border-slate-700/50 text-slate-400 cursor-not-allowed"
                  data-testid="bot-username-input"
                  dir="ltr"
                />
                <p className="text-xs text-slate-500 mt-2">
                  يتم التغيير عبر @BotFather فقط
                </p>
              </div>
            </div>

            {/* Short Description */}
            <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/50 border border-slate-700/50 backdrop-blur">
              <label className="flex items-center gap-2 text-white font-semibold mb-3">
                <MessageSquare className="w-4 h-4 text-emerald-400" />
                وصف قصير
                <span className="text-xs text-slate-500 mr-auto">(يظهر في ملف البوت)</span>
              </label>
              <textarea
                value={config.bot_short_description || ""}
                onChange={(e) => handleInputChange("bot_short_description", e.target.value)}
                placeholder="وصف قصير عن البوت..."
                maxLength={120}
                rows={2}
                className="w-full px-4 py-3 rounded-xl bg-slate-800/50 border border-slate-700 text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500/50 focus:ring-2 focus:ring-cyan-500/20 resize-none"
                data-testid="bot-short-description-input"
              />
              <p className="text-xs text-slate-500 mt-2">
                {(config.bot_short_description || "").length}/120 حرف
              </p>
            </div>

            {/* Long Description */}
            <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/80 to-slate-800/50 border border-slate-700/50 backdrop-blur">
              <label className="flex items-center gap-2 text-white font-semibold mb-3">
                <FileText className="w-4 h-4 text-blue-400" />
                وصف تفصيلي
                <span className="text-xs text-slate-500 mr-auto">(يظهر عند فتح البوت)</span>
              </label>
              <textarea
                value={config.bot_description || ""}
                onChange={(e) => handleInputChange("bot_description", e.target.value)}
                placeholder="وصف تفصيلي كامل عن البوت وميزاته..."
                maxLength={512}
                rows={5}
                className="w-full px-4 py-3 rounded-xl bg-slate-800/50 border border-slate-700 text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500/50 focus:ring-2 focus:ring-cyan-500/20 resize-none"
                data-testid="bot-description-input"
              />
              <p className="text-xs text-slate-500 mt-2">
                {(config.bot_description || "").length}/512 حرف
              </p>
            </div>

            {/* Action Buttons */}
            <div className="flex gap-3 flex-wrap sticky bottom-4 z-10">
              <button
                onClick={saveChanges}
                disabled={saving || !config.bot_token}
                className="flex-1 min-w-[200px] flex items-center justify-center gap-2 px-6 py-3.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-600 hover:to-blue-700 text-white font-semibold shadow-lg shadow-cyan-500/25 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                data-testid="save-changes-btn"
              >
                {saving ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    <span>جاري الحفظ...</span>
                  </>
                ) : (
                  <>
                    <Save className="w-5 h-5" />
                    <span>حفظ التغييرات</span>
                  </>
                )}
              </button>

              <button
                onClick={syncFromTelegram}
                disabled={syncing || !config.bot_token}
                className="flex items-center gap-2 px-5 py-3.5 rounded-xl bg-slate-800/50 hover:bg-slate-800 border border-slate-700 text-white transition-all disabled:opacity-50"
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

        {/* Footer info */}
        <div className="mt-8 text-center text-xs text-slate-500">
          <p>جميع التغييرات تتم مباشرة مع Telegram API عبر Bot Token</p>
        </div>
      </div>
    </div>
  );
};

export default BotManagement;
