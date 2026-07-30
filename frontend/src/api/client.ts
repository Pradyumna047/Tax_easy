import type { Lang } from "../i18n/translations";
import type { TaxProfile } from "../profile/ProfileContext";
import { getSessionId } from "./session";

export interface Citation {
  label: string;
  source_url: string;
  source_type: string;
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
  lang: Lang;
}

export interface HistoryMessage {
  role: "user" | "assistant";
  content: string;
}

function toProfilePayload(profile: TaxProfile) {
  return {
    marital_status: profile.maritalStatus,
    tax_class: profile.taxClass,
    state: profile.state,
    church_tax: profile.churchTax,
    employment_status: profile.employmentStatus,
    annual_gross_income: profile.annualGrossIncome,
    has_capital_income: profile.hasCapitalIncome,
    has_rental_income: profile.hasRentalIncome,
    has_side_income: profile.hasSideIncome,
    number_of_children: profile.numberOfChildren,
    commute_distance_km: profile.commuteDistanceKm,
    home_office_days: profile.homeOfficeDays,
    further_education_expenses: profile.furtherEducationExpenses,
    retirement_contributions: profile.retirementContributions,
    donation_amount: profile.donationAmount,
    medical_expenses: profile.medicalExpenses,
    owns_real_estate: profile.ownsRealEstate,
    rents_out_property: profile.rentsOutProperty,
    additional_notes: profile.additionalNotes,
  };
}

export async function sendChatMessage(
  message: string,
  lang: Lang,
  history: HistoryMessage[] = [],
  profile?: TaxProfile,
): Promise<ChatResponse> {
  const hasProfileData = profile && Object.values(profile).some((v) => v !== undefined && v !== "");

  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      lang,
      history,
      profile: hasProfileData ? toProfilePayload(profile) : undefined,
      session_id: getSessionId(),
    }),
  });

  if (!response.ok) {
    throw new Error(`Chat request failed with status ${response.status}`);
  }

  return response.json() as Promise<ChatResponse>;
}

/**
 * Records a profile submission for later analysis. Fire-and-forget: analytics must never
 * interfere with the user's actual interaction, so failures are swallowed.
 */
export async function submitProfileForAnalytics(profile: TaxProfile, lang: Lang): Promise<void> {
  try {
    await fetch("/api/analytics/profile-submit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        profile: toProfilePayload(profile),
        lang,
        session_id: getSessionId(),
      }),
    });
  } catch {
    // Ignored on purpose - see above.
  }
}
