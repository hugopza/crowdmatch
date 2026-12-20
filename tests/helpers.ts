import type { FollowerPage, FollowerSource, OverlapResult, ProfileState, ReasonCode } from "../src/types.ts";

export const COMPLETE = {
  name: "prova",
  idNamespace: "sintètic",
  coverage: "attested-complete",
  estimated: false,
} as const;

/** Font a mida: cada prova hi posa només el comportament que vol provar. */
export function customSource(
  getPage: (profile: string, cursor: string | null) => unknown,
  getState: (profile: string) => unknown = (profile) => ({ profileId: profile, exactTotal: null, revision: "r1" }),
): FollowerSource {
  return {
    capabilities: COMPLETE,
    getState: async (profile) => getState(profile) as ProfileState,
    getPage: async (profile, cursor) => getPage(profile, cursor) as FollowerPage,
  };
}

export function reasonsOf(result: OverlapResult): readonly ReasonCode[] {
  return result.status === "verified" ? [] : result.reasons;
}
