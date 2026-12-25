Author review and publication checklist
[x] Recover the original Phase23A raw-data audit and Phase23D annotation-event-alignment notebooks from prior saved records (rc2).
[ ] Review notebook source for ownership, personal identifiers and third-party code; inspect source conditions and permission to share aggregate results.
[x] Author selected all rights reserved; permission for reuse upon author request. See LICENSE. No general open-source license is granted.
[ ] Validate omitted intermediate archive access routes and ideally run the full pipeline in a clean environment; document any remaining unavailable dependencies.
[ ] Confirm author name/affiliation and optional ORCID in citation metadata.
[x] Repository created by author and downloaded archive supplied for verification. All 68 uploaded files matched the rc3 package byte for byte; all 124 aggregate checks passed. Two hidden metadata files were absent.
[ ] Apply the v1.0.0 metadata and checksum updates, including the missing .gitignore and .zenodo.json. Verify the resulting archive against the final package.
[ ] Create a GitHub release tagged v1.0.0 after final author review and verification of the final files.
[ ] Manually create a Zenodo software deposit of the exact release archive. Remove the default CC BY 4.0 license and select Add custom in the Licenses and rights section. Enter title: "All rights reserved — reuse permission upon request". Copy the LICENSE notice into its description, and optionally link to the versioned LICENSE on GitHub.
[ ] Verify that the custom rights notice, file access settings, author metadata, and exact release content are correct before publishing. Do not enable automatic GitHub–Zenodo deposition unless its license handling is verified to preserve this policy. The draft .zenodo.json deliberately does not invent a license identifier and is not sufficient by itself for automatic publication.
[ ] Publish the verified record and obtain its version-specific DOI.
[ ] Insert the verified GitHub URL and version DOI in the manuscript Data and Code Availability section.
Public GitHub repositories permit viewing and forking under GitHub's terms even without an open-source license. If the author instead wants access itself to require permission, keep the repository private and restrict archive files.
Suggested manuscript wording (only after the repository and DOI are verified):
"The audit notebooks, reconstruction scripts and aggregate results are publicly accessible for scholarly inspection at [GitHub URL] and archived at [version DOI]. Permission for reuse of the original author-owned materials may be requested from the corresponding author. Third-party datasets remain subject to their original terms."
Official instructions: https://docs.github.com/en/repositories/archiving-a-github-repository/referencing-and-citing-content
Zenodo licenses: https://help.zenodo.org/docs/deposit/describe-records/licenses/
GitHub licensing: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository
Status: author-supplied repository archive verified at rc3; final-version files prepared. The final tag, public accessibility and DOI remain to be verified. No permission to redistribute third-party source records is implied.
