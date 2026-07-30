import { useLanguage } from "../i18n/LanguageContext";
import type { Lang } from "../i18n/translations";

const OPTIONS: { value: Lang; label: string }[] = [
  { value: "de", label: "DE" },
  { value: "en", label: "EN" },
];

export function LanguageToggle() {
  const { lang, setLang, t } = useLanguage();

  return (
    <div className="language-toggle" role="group" aria-label={t("languageToggleLabel")}>
      {OPTIONS.map((option) => (
        <button
          key={option.value}
          className={option.value === lang ? "active" : ""}
          onClick={() => setLang(option.value)}
          type="button"
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
