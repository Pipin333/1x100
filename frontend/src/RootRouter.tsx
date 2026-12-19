import { useEffect, useState } from "react";
import AccessGate from "./AccessGate";
import { InstallPromptBanner } from "./components/InstallPromptBanner";
import { LandingPage } from "./components/LandingPage";

function getCurrentPath(): string {
  return typeof window === "undefined" ? "/" : window.location.pathname;
}

/**
 * Router liviano entre la landing pública (/) y la aplicación operativa (/app).
 */
export default function RootRouter() {
  const [path, setPath] = useState<string>(getCurrentPath);

  useEffect(() => {
    const onPopState = () => setPath(getCurrentPath());
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  function navigate(to: "/" | "/app") {
    if (window.location.pathname !== to) {
      window.history.pushState({}, "", to);
    }
    setPath(to);
    window.scrollTo({ top: 0 });
  }

  const inApp = path.startsWith("/app");

  return (
    <>
      {inApp ? (
        <AccessGate onGoLanding={() => navigate("/")} />
      ) : (
        <LandingPage onStartDemo={() => navigate("/app")} />
      )}
      <InstallPromptBanner elevated={inApp} />
    </>
  );
}
