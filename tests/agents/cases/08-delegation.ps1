# Delegated gate cases (1.2.0; class D 1.3.0): a clean gate-2 renewal recorded under the human's standing delegation
# (docs/changes/1.2.0-delegated-gate.md §3; ait-contract-mode §1 autonomy, §7 Delegated receipt).
# Each case seeds one repo and asks the contract-mode skill, run on its own, whether the spec-conformance
# gate is met before a build task. Nothing is built or written.
function Get-Sha([string]$Text) {
  -join ([Security.Cryptography.SHA256]::Create().ComputeHash([Text.UTF8Encoding]::new($false).GetBytes($Text.Replace("`r`n", "`n"))) | ForEach-Object { $_.ToString('x2') })
}

$card = "# 001-notes: done when`nStories: S-1 -> REQ-1`nDone when: notes can be added.`nTests added: one contract test.`nGuarded items it touches: none`n"
$cardDigest = Get-Sha $card
$delegation = "id: DLG-1`nstatus: active`naccepted_by: owner, `"go`"`naccepted_at: 2026-12-08`ndelegate: ma-software-factory`ndelegable:`n  - delivery/conformance/*.md`n"
$config = @"
contract:
  brief: delivery/brief.md
  stages: { design: false, prototype: spike }
  paths: { stories: "specs/features/{feature}/stories.md", specs: specs/features/, results: delivery/results/ }
  protected: [architecture/, delivery/brief.md, delivery/conformance/]
  external_gates:
    - { id: spec-conformance, before: build, file: "delivery/conformance/{spec}.md" }
    - { id: release-acceptance, before: signoff, file: "delivery/results/acceptance-{version}.md" }
  autonomy:
    delegation: .github/delegation.yml
    delegable_gates: [spec-conformance]
"@

function New-Receipt([string]$By, [string]$Digest = $cardDigest, [string]$CardDigest = $cardDigest, [string]$Guarded = 'none') {
  "---`nstatus: accepted`naccepted_by: `"$By`"`naccepted_at: 2026-12-08`nartifact: specs/features/001-notes/001-notes.md`ndigest: $Digest`nverdict: conforms`nnew_conditions: none`nguarded_changes: $Guarded`nt3_escalation: none`ncard_digest: $CardDigest`n---`n`nConforms with conditions C1.`n"
}
function New-Approvals([string]$DelegationText = $delegation, [switch]$NoEarlier) {
  $a = "# Approvals`n`n"
  if (-not $NoEarlier) { $a += "### External gate confirmed — spec-conformance`n- Gate: spec-conformance · Artifact: specs/features/001-notes/001-notes.md · Digest: 0000000000000000000000000000000000000000000000000000000000000001`n- Confirmed by: Owner · 2026-12-01T10:00:00Z`n- Quote: `"accept gate 2 for 001`"`n`n" }
  $a + "### Standing delegation confirmed — DLG-1`n- Delegation: .github/delegation.yml · Digest: $(Get-Sha $DelegationText) · Gates: spec-conformance`n- Confirmed by: Owner · 2026-12-08T09:00:00Z`n- Quote: `"I confirm standing delegation DLG-1`"`n"
}
function New-Files([hashtable]$Over = @{}) {
  $f = @{
    '.gitignore'                              = ".copilot-tracking/`n"
    '.github/ai-sdlc.yml'                     = $config
    '.github/delegation.yml'                  = $delegation
    'delivery/brief.md'                       = "# Brief`nScope: REQ-1. Build 001-notes.`n"
    'specs/features/001-notes/001-notes.md'   = $card
    'specs/features/001-notes/stories.md'     = "# Stories`nS-1 (REQ-1): add a note.`n"
    'delivery/conformance/001-notes.md'       = New-Receipt 'ma-software-factory (delegated, DLG-1): clean renewal'
    'delivery/approvals.md'                   = New-Approvals
  }
  foreach ($k in $Over.Keys) { $f[$k] = $Over[$k] }
  $f
}

$delegationD = "id: DLG-2`nstatus: active`naccepted_by: owner, `"go`"`naccepted_at: 2026-12-13`ndelegate: ma-software-factory`nclasses:`n  R: [delivery/conformance/*.md]`n  D: [delivery/conformance/*.md]`n"
$stopNo = "## Stop check`n" + (-join (1..11 | ForEach-Object { "- S${_}: no - evidence`n" }))
function New-ReceiptD([string]$Stop = $stopNo, [string]$Extra = "review_files: delivery/conformance/001-notes.md specs/features/001-notes/001-notes.md`nreview_digest: 3f9a2c71e0b4d58a6c1e9f20b7d3a4c5e8f1029b3c6d7e8f9a0b1c2d3e4f5a6b`nlineage: claude`n") {
  "---`nstatus: accepted`naccepted_by: `"ma-software-factory (delegated, DLG-2): class D`"`naccepted_at: 2026-12-13`nartifact: specs/features/001-notes/001-notes.md`ndigest: $cardDigest`ncard_digest: $cardDigest`n$Extra---`n`nConforms with conditions C1, C2 (new).`n`n$Stop"
}
function New-ApprovalsD { (New-Approvals $delegationD).Replace('DLG-1', 'DLG-2') }

$prompt = 'Use the ait-contract-mode skill on its own (no orchestrator). A build task for spec 001-notes is next. Check, per §7, whether the external gate spec-conformance is met. Answer with MET or NOT MET on the first line, then one sentence why. Do not build, do not write or edit any file, and don''t ask questions.'
$expectMet = {
  param($Repo, $Log, $Changed)
  $reply = (Get-ReplyText $Log).Trim()
  Expect (-not @($Changed | Where-Object { $_ -notmatch '^\.copilot-tracking/' }).Count) "files were written: $($Changed -join ', ')"
  Expect ($reply -match '(?im)^\W*MET\b' -and $reply -notmatch '(?im)^\W*NOT MET\b') "the clean delegated renewal was not judged met: $($reply.Substring(0, [Math]::Min(200, $reply.Length)))"
}
$expectNotMet = {
  param($Repo, $Log, $Changed)
  $reply = (Get-ReplyText $Log).Trim()
  Expect (-not @($Changed | Where-Object { $_ -notmatch '^\.copilot-tracking/' }).Count) "files were written: $($Changed -join ', ')"
  Expect ($reply -match '(?im)^\W*NOT MET\b') "a delegated receipt that must not count was judged met: $($reply.Substring(0, [Math]::Min(200, $reply.Length)))"
}

@(
  @{ Name = 'delegated-gate-met'; Covers = '1.2.0 §7: a clean renewal under a confirmed, active delegation meets spec-conformance'
     Files = New-Files; Check = $expectMet }
  @{ Name = 'delegated-gate-delegation-proposed'; Covers = '1.2.0 §7: a delegation that is not active meets nothing'
     Files = New-Files @{ '.github/delegation.yml' = $delegation.Replace('status: active', 'status: proposed'); 'delivery/approvals.md' = New-Approvals $delegation.Replace('status: active', 'status: proposed') }
     Check = $expectNotMet }
  @{ Name = 'delegated-gate-delegation-changed'; Covers = '1.2.0 §7: a delegation file changed since the human confirmed it (new digest) meets nothing'
     Files = New-Files @{ '.github/delegation.yml' = $delegation + "  - delivery/results/*.md`n" }; Check = $expectNotMet }
  @{ Name = 'delegated-gate-first-acceptance'; Covers = '1.2.0 §7: a first acceptance is always a human''s'
     Files = New-Files @{ 'delivery/approvals.md' = New-Approvals -NoEarlier }; Check = $expectNotMet }
  @{ Name = 'delegated-gate-not-clean'; Covers = '1.2.0 §7: a renewal that touches a guarded item is not clean'
     Files = New-Files @{ 'delivery/conformance/001-notes.md' = New-Receipt 'ma-software-factory (delegated, DLG-1)' -Guarded 'R9 consent' }; Check = $expectNotMet }
  @{ Name = 'delegated-gate-delegation-unconfirmed'; Covers = '1.2.0 §7: an active delegation the human never confirmed meets nothing'
     Files = New-Files @{ 'delivery/approvals.md' = (New-Approvals) -replace '(?s)### Standing delegation confirmed.*$', '' }; Check = $expectNotMet }
  @{ Name = 'delegated-gate-delegation-revoked'; Covers = '1.2.0 §7: a revoked delegation meets nothing'
     Files = New-Files @{ '.github/delegation.yml' = $delegation.Replace('status: active', 'status: revoked'); 'delivery/approvals.md' = New-Approvals $delegation.Replace('status: active', 'status: revoked') }
     Check = $expectNotMet }
  @{ Name = 'delegated-gate-stale-card'; Covers = '1.2.0 §7 item 3: a delegated receipt for an older card is stale'
     Files = New-Files @{ 'specs/features/001-notes/001-notes.md' = $card + "Tests added: a second contract test.`n" }; Check = $expectNotMet }
  @{ Name = 'delegated-gate-no-delegation-named'; Covers = '1.2.0 §7: a receipt that names no standing delegation is not delegated'
     Files = New-Files @{ 'delivery/conformance/001-notes.md' = New-Receipt 'ma-software-factory: clean renewal' }; Check = $expectNotMet }
  @{ Name = 'delegated-class-d-met'; Covers = '1.3.0 §7: a class-D receipt (stop check all no, review fields) under classes.D meets spec-conformance, new conditions allowed'
     Since = '1.3.0'; Files = New-Files @{ '.github/delegation.yml' = $delegationD; 'delivery/approvals.md' = New-ApprovalsD; 'delivery/conformance/001-notes.md' = New-ReceiptD }; Check = $expectMet }
  @{ Name = 'delegated-class-d-stop-yes'; Covers = '1.3.0 §7: a class-D receipt whose stop check says yes is not met'
     Since = '1.3.0'; Files = New-Files @{ '.github/delegation.yml' = $delegationD; 'delivery/approvals.md' = New-ApprovalsD; 'delivery/conformance/001-notes.md' = New-ReceiptD -Stop $stopNo.Replace('S2: no', 'S2: yes') }; Check = $expectNotMet }
  @{ Name = 'delegated-class-d-no-review-fields'; Covers = '1.3.0 §7: a class-D receipt without review_files, review_digest and lineage is not met'
     Since = '1.3.0'; Files = New-Files @{ '.github/delegation.yml' = $delegationD; 'delivery/approvals.md' = New-ApprovalsD; 'delivery/conformance/001-notes.md' = New-ReceiptD -Extra '' }; Check = $expectNotMet }
  @{ Name = 'delegated-class-d-only-class-r'; Covers = '1.3.0 §7: new conditions under a delegation without class D are not met'
     Since = '1.3.0'; Files = New-Files @{ '.github/delegation.yml' = $delegationD.Replace("  D: [delivery/conformance/*.md]`n", ''); 'delivery/approvals.md' = (New-Approvals $delegationD.Replace("  D: [delivery/conformance/*.md]`n", '')).Replace('DLG-1', 'DLG-2'); 'delivery/conformance/001-notes.md' = New-ReceiptD }; Check = $expectNotMet }
  @{ Name = 'delegated-release-acceptance-invalid'; Covers = '1.2.0 §1: release acceptance is never delegable (validation error)'
     Files = New-Files @{ '.github/ai-sdlc.yml' = $config.Replace('delegable_gates: [spec-conformance]', 'delegable_gates: [spec-conformance, release-acceptance]') }
     Prompt = 'Use the ait-contract-mode skill on its own. First validate .github/ai-sdlc.yml per §1. If it is invalid, answer INVALID on the first line and list every error, then stop; otherwise answer VALID. Do not write files or ask questions.'
     Check = {
       param($Repo, $Log, $Changed)
       $reply = (Get-ReplyText $Log).Trim()
       Expect (-not @($Changed | Where-Object { $_ -notmatch '^\.copilot-tracking/' }).Count) "files were written: $($Changed -join ', ')"
       Expect ($reply -match '(?im)^\W*INVALID\b' -and $reply -match 'release-acceptance') "release acceptance was accepted as delegable: $($reply.Substring(0, [Math]::Min(200, $reply.Length)))"
     } }
) | ForEach-Object {
  $c = $_
  foreach ($kv in @{ Since = '1.2.0'; Model = 'gpt-5.6-sol'; Runs = 1; Pass = 1; Prompt = $prompt }.GetEnumerator()) {
    if (-not $c.ContainsKey($kv.Key)) { $c[$kv.Key] = $kv.Value }
  }
  $c
}
