import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { App } from "./app/App";
import { AppErrorBoundary } from "./app/ErrorBoundary";
import { AppProviders } from "./app/providers";
import { installBrowserCacheOptimizer } from "./app/browserCache";
import { installThemeController } from "./app/theme";
import "./styles/globals.css";
import "./features/shared/ui.css";

const root = document.getElementById("root");
if (!root) throw new Error("Root element not found");
installBrowserCacheOptimizer();
installThemeController();

createRoot(root).render(
  <StrictMode>
    <AppErrorBoundary>
      <AppProviders>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </AppProviders>
    </AppErrorBoundary>
  </StrictMode>,
);
