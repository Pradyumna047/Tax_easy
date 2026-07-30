import { ChatWindow } from "./components/ChatWindow";
import { DisclaimerBanner } from "./components/DisclaimerBanner";
import { LanguageToggle } from "./components/LanguageToggle";
import { SettingsSidebar } from "./components/SettingsSidebar";
import { TaxProfileSection } from "./components/TaxProfileSection";
import { ThemeToggle } from "./components/ThemeToggle";
import { useLanguage } from "./i18n/LanguageContext";

function App() {
  const { t } = useLanguage();

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <div className="brand-mark">§</div>
          <div className="brand-text">
            <h1>
              <span className="gradient-text">{t("appName")}</span>
            </h1>
            <p>{t("tagline")}</p>
          </div>
        </div>
        {/* Visible on small screens only - the same controls live in SettingsSidebar on desktop. */}
        <div className="header-controls">
          <ThemeToggle />
          <LanguageToggle />
        </div>
      </header>
      <DisclaimerBanner />
      <TaxProfileSection />
      <ChatWindow />
      <SettingsSidebar />
    </div>
  );
}

export default App;
