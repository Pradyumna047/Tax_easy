import { useLanguage } from "../i18n/LanguageContext";

export function DisclaimerBanner() {
  const { t } = useLanguage();
  return <div className="disclaimer-banner">{t("disclaimer")}</div>;
}
