import type { Lang } from "../i18n/translations";

export interface Option {
  value: string;
  label: Record<Lang, string>;
}

// Keep option codes in sync with backend/app/rag/prompt.py's _VALUE_LABELS.

export const maritalStatusOptions: Option[] = [
  { value: "single", label: { de: "Ledig", en: "Single" } },
  { value: "married_joint", label: { de: "Verheiratet (Zusammenveranlagung)", en: "Married (joint filing)" } },
  { value: "married_separate", label: { de: "Verheiratet (Einzelveranlagung)", en: "Married (separate filing)" } },
  { value: "divorced", label: { de: "Geschieden", en: "Divorced" } },
  { value: "widowed", label: { de: "Verwitwet", en: "Widowed" } },
];

export const taxClassOptions: Option[] = [
  { value: "1", label: { de: "Steuerklasse I", en: "Tax class I" } },
  { value: "2", label: { de: "Steuerklasse II", en: "Tax class II" } },
  { value: "3", label: { de: "Steuerklasse III", en: "Tax class III" } },
  { value: "4", label: { de: "Steuerklasse IV", en: "Tax class IV" } },
  { value: "5", label: { de: "Steuerklasse V", en: "Tax class V" } },
  { value: "6", label: { de: "Steuerklasse VI", en: "Tax class VI" } },
];

export const employmentStatusOptions: Option[] = [
  { value: "employed", label: { de: "Angestellt", en: "Employed" } },
  { value: "self_employed", label: { de: "Selbstständig", en: "Self-employed" } },
  { value: "freelancer", label: { de: "Freiberufler/in", en: "Freelancer" } },
  { value: "civil_servant", label: { de: "Beamter/Beamtin", en: "Civil servant" } },
  { value: "unemployed", label: { de: "Arbeitslos", en: "Unemployed" } },
  { value: "retired", label: { de: "Rentner/in", en: "Retired" } },
  { value: "student", label: { de: "Student/in", en: "Student" } },
];

export const germanStateOptions: Option[] = [
  { value: "BW", label: { de: "Baden-Württemberg", en: "Baden-Württemberg" } },
  { value: "BY", label: { de: "Bayern", en: "Bavaria" } },
  { value: "BE", label: { de: "Berlin", en: "Berlin" } },
  { value: "BB", label: { de: "Brandenburg", en: "Brandenburg" } },
  { value: "HB", label: { de: "Bremen", en: "Bremen" } },
  { value: "HH", label: { de: "Hamburg", en: "Hamburg" } },
  { value: "HE", label: { de: "Hessen", en: "Hesse" } },
  { value: "MV", label: { de: "Mecklenburg-Vorpommern", en: "Mecklenburg-Vorpommern" } },
  { value: "NI", label: { de: "Niedersachsen", en: "Lower Saxony" } },
  { value: "NW", label: { de: "Nordrhein-Westfalen", en: "North Rhine-Westphalia" } },
  { value: "RP", label: { de: "Rheinland-Pfalz", en: "Rhineland-Palatinate" } },
  { value: "SL", label: { de: "Saarland", en: "Saarland" } },
  { value: "SN", label: { de: "Sachsen", en: "Saxony" } },
  { value: "ST", label: { de: "Sachsen-Anhalt", en: "Saxony-Anhalt" } },
  { value: "SH", label: { de: "Schleswig-Holstein", en: "Schleswig-Holstein" } },
  { value: "TH", label: { de: "Thüringen", en: "Thuringia" } },
];
