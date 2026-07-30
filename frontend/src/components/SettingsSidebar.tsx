import { useLanguage } from "../i18n/LanguageContext";
import { LanguageToggle } from "./LanguageToggle";
import { ThemeToggle } from "./ThemeToggle";

export function SettingsSidebar() {
  const { t } = useLanguage();

  return (
    <aside className="sidebar-right">
      <div className="sidebar-card">
        <h2 className="sidebar-card-title">{t("settingsTitle")}</h2>

        <div className="settings-row">
          <span className="settings-row-label">{t("settingsAppearance")}</span>
          <ThemeToggle />
        </div>

        <div className="settings-row">
          <span className="settings-row-label">{t("languageToggleLabel")}</span>
          <LanguageToggle />
        </div>
      </div>

      <div className="sidebar-card">
        <h2 className="sidebar-card-title">{t("settingsKnowledgeBase")}</h2>
        <div className="kb-badges">
          <span className="kb-badge">EStG</span>
          <span className="kb-badge">UStG</span>
          <span className="kb-badge">AO</span>
          <span className="kb-badge">BFH</span>
        </div>
        <p className="sidebar-card-note">{t("settingsKnowledgeBaseNote")}</p>
      </div>
    </aside>
  );
}
