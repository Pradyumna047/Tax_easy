import { useEffect, useRef, useState } from "react";
import { submitProfileForAnalytics } from "../api/client";
import {
  employmentStatusOptions,
  germanStateOptions,
  maritalStatusOptions,
  taxClassOptions,
  type Option,
} from "../data/profileOptions";
import { useLanguage } from "../i18n/LanguageContext";
import type { TranslationKey } from "../i18n/translations";
import { useProfile, type TaxProfile } from "../profile/ProfileContext";

function SelectField({
  label,
  value,
  options,
  onChange,
  placeholder,
}: {
  label: string;
  value: string | undefined;
  options: Option[];
  onChange: (value: string) => void;
  placeholder: string;
}) {
  const { lang } = useLanguage();
  return (
    <label className="profile-field">
      <span className="profile-field-label">{label}</span>
      <select value={value ?? ""} onChange={(e) => onChange(e.target.value)}>
        <option value="">{placeholder}</option>
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label[lang]}
          </option>
        ))}
      </select>
    </label>
  );
}

function NumberField({
  label,
  value,
  onChange,
  min = 0,
}: {
  label: string;
  value: number | undefined;
  onChange: (value: number | undefined) => void;
  min?: number;
}) {
  return (
    <label className="profile-field">
      <span className="profile-field-label">{label}</span>
      <input
        type="number"
        min={min}
        value={value ?? ""}
        onChange={(e) => onChange(e.target.value === "" ? undefined : Number(e.target.value))}
      />
    </label>
  );
}

function CheckboxField({
  label,
  checked,
  onChange,
}: {
  label: string;
  checked: boolean | undefined;
  onChange: (value: boolean) => void;
}) {
  return (
    <label className="profile-checkbox">
      <input type="checkbox" checked={checked ?? false} onChange={(e) => onChange(e.target.checked)} />
      <span>{label}</span>
    </label>
  );
}

export function TaxProfileSection() {
  const { lang, t } = useLanguage();
  const { profile, filledCount, totalCount, updateField, clearProfile } = useProfile();
  const [isOpen, setIsOpen] = useState(false);
  const [justApplied, setJustApplied] = useState(false);
  const appliedTimer = useRef<number>();

  useEffect(() => () => window.clearTimeout(appliedTimer.current), []);

  // Entries are already kept locally as they're typed and sent with every question, so this
  // submits the snapshot for analytics, confirms it, and closes the panel (which only
  // collapses on narrow screens).
  function handleApply() {
    if (filledCount > 0) {
      void submitProfileForAnalytics(profile, lang);
    }
    setJustApplied(true);
    window.clearTimeout(appliedTimer.current);
    appliedTimer.current = window.setTimeout(() => setJustApplied(false), 2000);
    setIsOpen(false);
  }

  const subtitleTemplate = filledCount > 0 ? t("profileBarSubtitleFilled") : t("profileBarSubtitleEmpty");
  const subtitle = subtitleTemplate
    .replace("{filled}", String(filledCount))
    .replace("{total}", String(totalCount));

  const set = <K extends keyof TaxProfile>(field: K) => (value: TaxProfile[K]) => updateField(field, value);
  const label = (key: TranslationKey) => t(key);

  return (
    <div className="profile-bar-wrap">
      <div className="profile-bar">
        <div>
          <div className="profile-bar-title">{t("profileBarTitle")}</div>
          <div className="profile-bar-subtitle">{subtitle}</div>
        </div>
        <button type="button" className="profile-toggle-button" onClick={() => setIsOpen((v) => !v)}>
          {isOpen ? t("profileClose") : filledCount > 0 ? t("profileEdit") : t("profileOpen")}
        </button>
      </div>

      <div className={`profile-panel${isOpen ? " profile-panel--open" : ""}`}>
          <p className="profile-privacy-note">{t("profilePrivacyNote")}</p>

          <div className="profile-section">
            <h3>{label("profileSectionFiling")}</h3>
            <div className="profile-grid">
              <SelectField
                label={label("profileMaritalStatus")}
                value={profile.maritalStatus}
                options={maritalStatusOptions}
                onChange={set("maritalStatus")}
                placeholder={t("profileSelectPlaceholder")}
              />
              <SelectField
                label={label("profileTaxClass")}
                value={profile.taxClass}
                options={taxClassOptions}
                onChange={set("taxClass")}
                placeholder={t("profileSelectPlaceholder")}
              />
              <SelectField
                label={label("profileState")}
                value={profile.state}
                options={germanStateOptions}
                onChange={set("state")}
                placeholder={t("profileSelectPlaceholder")}
              />
            </div>
            <CheckboxField
              label={label("profileChurchTax")}
              checked={profile.churchTax}
              onChange={set("churchTax")}
            />
          </div>

          <div className="profile-section">
            <h3>{label("profileSectionEmployment")}</h3>
            <div className="profile-grid">
              <SelectField
                label={label("profileEmploymentStatus")}
                value={profile.employmentStatus}
                options={employmentStatusOptions}
                onChange={set("employmentStatus")}
                placeholder={t("profileSelectPlaceholder")}
              />
              <NumberField
                label={label("profileAnnualIncome")}
                value={profile.annualGrossIncome}
                onChange={set("annualGrossIncome")}
              />
            </div>
            <div className="profile-checkbox-row">
              <CheckboxField
                label={label("profileHasCapitalIncome")}
                checked={profile.hasCapitalIncome}
                onChange={set("hasCapitalIncome")}
              />
              <CheckboxField
                label={label("profileHasRentalIncome")}
                checked={profile.hasRentalIncome}
                onChange={set("hasRentalIncome")}
              />
              <CheckboxField
                label={label("profileHasSideIncome")}
                checked={profile.hasSideIncome}
                onChange={set("hasSideIncome")}
              />
            </div>
          </div>

          <div className="profile-section">
            <h3>{label("profileSectionFamily")}</h3>
            <div className="profile-grid">
              <NumberField
                label={label("profileNumberOfChildren")}
                value={profile.numberOfChildren}
                onChange={set("numberOfChildren")}
              />
            </div>
          </div>

          <div className="profile-section">
            <h3>{label("profileSectionDeductions")}</h3>
            <div className="profile-grid">
              <NumberField
                label={label("profileCommuteDistance")}
                value={profile.commuteDistanceKm}
                onChange={set("commuteDistanceKm")}
              />
              <NumberField
                label={label("profileHomeOfficeDays")}
                value={profile.homeOfficeDays}
                onChange={set("homeOfficeDays")}
              />
              <NumberField
                label={label("profileEducationExpenses")}
                value={profile.furtherEducationExpenses}
                onChange={set("furtherEducationExpenses")}
              />
              <NumberField
                label={label("profileRetirementContributions")}
                value={profile.retirementContributions}
                onChange={set("retirementContributions")}
              />
              <NumberField
                label={label("profileDonations")}
                value={profile.donationAmount}
                onChange={set("donationAmount")}
              />
              <NumberField
                label={label("profileMedicalExpenses")}
                value={profile.medicalExpenses}
                onChange={set("medicalExpenses")}
              />
            </div>
          </div>

          <div className="profile-section">
            <h3>{label("profileSectionProperty")}</h3>
            <div className="profile-checkbox-row">
              <CheckboxField
                label={label("profileOwnsRealEstate")}
                checked={profile.ownsRealEstate}
                onChange={set("ownsRealEstate")}
              />
              <CheckboxField
                label={label("profileRentsOutProperty")}
                checked={profile.rentsOutProperty}
                onChange={set("rentsOutProperty")}
              />
            </div>
          </div>

          <div className="profile-section">
            <label className="profile-field">
              <span className="profile-field-label">{label("profileNotes")}</span>
              <textarea
                rows={2}
                maxLength={1000}
                value={profile.additionalNotes ?? ""}
                placeholder={t("profileNotesPlaceholder")}
                onChange={(e) => set("additionalNotes")(e.target.value)}
              />
            </label>
          </div>

          <div className="profile-actions">
            <button type="button" className="profile-clear-button" onClick={clearProfile}>
              {t("profileClear")}
            </button>
            <button
              type="button"
              className={`profile-submit-button${justApplied ? " is-applied" : ""}`}
              onClick={handleApply}
            >
              {justApplied ? t("profileSubmitted") : t("profileSubmit")}
            </button>
          </div>
      </div>
    </div>
  );
}
