import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

export interface TaxProfile {
  maritalStatus?: string;
  taxClass?: string;
  state?: string;
  churchTax?: boolean;
  employmentStatus?: string;
  annualGrossIncome?: number;
  hasCapitalIncome?: boolean;
  hasRentalIncome?: boolean;
  hasSideIncome?: boolean;
  numberOfChildren?: number;
  commuteDistanceKm?: number;
  homeOfficeDays?: number;
  furtherEducationExpenses?: number;
  retirementContributions?: number;
  donationAmount?: number;
  medicalExpenses?: number;
  ownsRealEstate?: boolean;
  rentsOutProperty?: boolean;
  additionalNotes?: string;
}

const STORAGE_KEY = "steuerassistent-tax-profile";
const EMPTY_PROFILE: TaxProfile = {};

function loadProfile(): TaxProfile {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    return stored ? (JSON.parse(stored) as TaxProfile) : EMPTY_PROFILE;
  } catch {
    return EMPTY_PROFILE;
  }
}

function countFilledFields(profile: TaxProfile): number {
  return Object.values(profile).filter((v) => v !== undefined && v !== null && v !== "").length;
}

interface ProfileContextValue {
  profile: TaxProfile;
  filledCount: number;
  totalCount: number;
  updateField: <K extends keyof TaxProfile>(field: K, value: TaxProfile[K]) => void;
  clearProfile: () => void;
}

const ProfileContext = createContext<ProfileContextValue | null>(null);

const TOTAL_FIELDS = 18;

export function ProfileProvider({ children }: { children: ReactNode }) {
  const [profile, setProfile] = useState<TaxProfile>(loadProfile);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(profile));
  }, [profile]);

  const value = useMemo<ProfileContextValue>(
    () => ({
      profile,
      filledCount: countFilledFields(profile),
      totalCount: TOTAL_FIELDS,
      updateField: (field, fieldValue) =>
        setProfile((prev) => ({
          ...prev,
          [field]: fieldValue === "" || fieldValue === undefined ? undefined : fieldValue,
        })),
      clearProfile: () => setProfile(EMPTY_PROFILE),
    }),
    [profile],
  );

  return <ProfileContext.Provider value={value}>{children}</ProfileContext.Provider>;
}

export function useProfile(): ProfileContextValue {
  const ctx = useContext(ProfileContext);
  if (!ctx) {
    throw new Error("useProfile must be used within a ProfileProvider");
  }
  return ctx;
}
