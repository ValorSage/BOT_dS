import React from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "sonner";
import BotManagement from "@/pages/BotManagement";

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Navigate to="/bot-management" replace />} />
          <Route path="/bot-management" element={<BotManagement />} />
        </Routes>
      </BrowserRouter>
      <Toaster
        position="top-center"
        richColors
        closeButton
        toastOptions={{
          style: {
            background: "rgba(15, 23, 42, 0.95)",
            border: "1px solid rgba(148, 163, 184, 0.2)",
            color: "white",
            backdropFilter: "blur(10px)",
          },
        }}
      />
    </div>
  );
}

export default App;
