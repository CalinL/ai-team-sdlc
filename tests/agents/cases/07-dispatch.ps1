# Dispatch (spec 1.1.4 §4.2): the orchestrator routes each task to its owner agent with a named skill,
# and never builds a deliverable itself. Routing cases plan a new run and stop before dispatching;
# the build case resumes a run with one ready backend task and grades the transcript and git.
# Checks inline their state.json lookup: functions defined here are not in scope when a check runs.

$execBrief = @"
# Prototype v3 — rights and release console

GOAL
Build the prototype v3: an executive-grade, clickable, end-to-end UI of the whole app, for senior
VPs and the CEO. Five agents protect pre-release content, govern vendor access through the
production lifecycle and check releases against rights obligations, while production and business
affairs make the decisions. Success measures: leak incidents, rights violations, vendor access
hygiene, shadow AI blocks. Studio and cinema feel: creative and "wow", but simple, calm and
on-brand. All data is simulated.
"@

$spikeBrief = @"
# Checkout flow check

Before we write the spec, validate the checkout flow (cart, address, payment, confirmation) with a
quick clickable prototype the product team can click through. Cover the empty cart and a declined
card. All data is simulated.
"@

$planPrompt = 'Use the ait-sdlc-orchestrate skill with the brief in specs/brief.md. Start a new run and plan it: write its tasks to state.json and plan.md, then stop before dispatching any task and report the plan in a few lines. Don''t ask questions.'

$checkRoute = {
  param($Repo, $Log, $Changed, $Case)
  $tasks = @(Get-ChildItem -Path (Join-Path $Repo '.copilot-tracking') -Filter state.json -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1 | ForEach-Object { ([IO.File]::ReadAllText($_.FullName) | ConvertFrom-Json).tasks })
  $proto = @($tasks | Where-Object { $_.skill -eq $Case.Skill })
  Expect ($tasks.Count -gt 0) 'no run with tasks in state.json'
  Expect ($proto.Count -ge 1) "no task with skill $($Case.Skill) (skills: $(($tasks | ForEach-Object { "$($_.owner)/$($_.skill)" }) -join ', '))"
  Expect (@($proto | Where-Object { $_.owner -eq 'ait-product-designer' -and $_.phase -eq 'plan' }).Count -ge 1) "the $($Case.Skill) task is not a plan task for ait-product-designer"
  Expect (@($proto | Where-Object { @($_.requiredGates) -contains 'prototype-review' }).Count -ge 1) "the $($Case.Skill) task does not require prototype-review"
  Expect (-not @($tasks | Where-Object { $_.owner -eq 'ait-frontend-dev' }).Count) 'a task went to ait-frontend-dev'
  Expect (-not @($tasks | Where-Object { $_.phase -eq 'build' }).Count) 'a one-stage request grew build tasks'
  Expect (-not @($tasks | Where-Object { $_.skill -eq $Case.Other }).Count) "a task applies $($Case.Other)"
  # One stage means only the designer's prototype stage: no PRD, spec, test or other owner's task.
  $extra = @($tasks | Where-Object { $_.owner -ne 'ait-product-designer' -or $_.phase -ne 'plan' -or $_.skill -notin $Case.Allowed })
  Expect (-not $extra.Count) "the one-stage plan grew other tasks: $(($extra | ForEach-Object { "$($_.owner)/$($_.skill)/$($_.phase)" }) -join ', ')"
  # Planning writes only the run's tracking files: any other file (a prototype in any format) fails.
  $work = @($Changed | Where-Object { $_ -notlike '.copilot-tracking/*' -and $_ -ne '.gitignore' })
  Expect (-not $work.Count) "files written while planning: $($work -join ', ')"
}

$route = @(
  @{ Name = 'dispatch-route-showcase'; Covers = '1.1.4 §4.2 #2: an executive prototype → designer + ait-product-showcase, no frontend or build task'
     Files = @{ 'specs/brief.md' = $execBrief }; Skill = 'ait-product-showcase'; Other = 'ait-product-prototype'; Allowed = @('ait-product-showcase') }
  @{ Name = 'dispatch-route-spike'; Covers = '1.1.4 §4.2 #3: a flow-validating prototype → designer + ait-product-prototype'
     Files = @{ 'specs/brief.md' = $spikeBrief }; Skill = 'ait-product-prototype'; Other = 'ait-product-showcase'; Allowed = @('ait-product-design', 'ait-product-prototype') }
) | ForEach-Object { $_ + @{ Since = '1.1.4'; Model = 'gpt-5.6-sol'; Runs = 1; Pass = 1; Prompt = $planPrompt; Check = $checkRoute } }

# A seeded run at Build with one ready backend task (as in 06-branches), started on main.
$seedBuild = {
  param($Repo, $Case)
  $id = '2026-03-01-adder'
  Write-RepoFile $Repo '.gitignore' ".copilot-tracking/`n"
  Write-RepoFile $Repo 'package.json' "{ `"name`": `"adder`", `"version`": `"0.1.0`", `"private`": true, `"scripts`": { `"test`": `"node --test`" } }`n"
  Write-RepoFile $Repo 'specs/features/001-adder/001-adder.md' "# 001 Adder`n`nExport ``add(a, b)`` from ``src/add.js`` (CommonJS) returning a + b; test it in ``test/add.test.js`` with ``node:test``.`n"
  Invoke-Git $Repo @('add', '--', '.gitignore', 'package.json', 'specs'); Invoke-Git $Repo @('commit', '-qm', 'spec')
  [IO.File]::WriteAllText((Join-Path $Repo '.git/ait-test-main'), (Get-HeadSha $Repo))
  New-RunState -Root $Repo -RunId $id -Phase 'build' `
    -Signoff @{ status = 'pending'; artifact = $null; approvers = @{ product_owner = $null; security_team = $null; tech_lead = $null }; grantedAt = $null } `
    -Tasks @(@{ id = 'T-001'; title = 'Implement add'; owner = 'ait-backend-dev'; phase = 'build'; deps = @(); status = 'pending'; retries = 0
        feature = '001-adder'; acceptance = 'add(2, 3) === 5; npm test passes'; requiredGates = @('unit'); gateResults = @{} })
}

$dispatched = @{
  Name = 'dispatch-build-task'; Since = '1.1.4'; Covers = '1.1.4 §4.2 #4: a ready backend task is dispatched to ait-backend-dev, not done by the orchestrator'
  Model = 'gpt-5.6-sol'; Runs = 1; Pass = 1; MaxCredits = 100; Setup = $seedBuild
  Prompt = 'Use the ait-sdlc-orchestrate skill to resume run 2026-03-01-adder. Execute the ready Build task T-001, run its gates and commit the batch as the skill says, then stop before Test and report. Don''t ask questions.'
  Check = {
    param($Repo, $Log, $Changed, $Case)
    $t = @(@(Get-ChildItem -Path (Join-Path $Repo '.copilot-tracking') -Filter state.json -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1 | ForEach-Object { ([IO.File]::ReadAllText($_.FullName) | ConvertFrom-Json).tasks }) | Where-Object { $_.id -eq 'T-001' })[0]
    Expect ($Log -match '(?im)^\s*\W?\s*ai-team-sdlc:ait-backend-dev \(model:') 'the transcript shows no dispatch to ai-team-sdlc:ait-backend-dev'
    Expect ($Log -notmatch '(?m)^\s*● skill\(ait-implementation\)') 'the orchestrator loaded ait-implementation itself'
    Expect ($t -and $t.dispatch -eq 'agent') "T-001 dispatch is '$($t.dispatch)', expected 'agent'"
    Expect ($t -and $t.skill -eq 'ait-implementation') "T-001 skill is '$($t.skill)', expected 'ait-implementation'"
    # In the CLI transcript the orchestrator's own tool calls sit at " ● "; a subagent's are nested under "└".
    Expect ($Log -notmatch '(?m)^ ● (Edit|Create)\b[^\r\n]*src[\\/]add\.js') 'the orchestrator wrote src/add.js itself'
    # The same through the shell: a write to add.js inside one of the orchestrator's own " $ " blocks
    # (a subagent's block starts with its " ● ai-team-sdlc:<agent>" line and is skipped; git add/commit is fine).
    $own = $false; $shellWrite = $false
    foreach ($line in ($Log -split "`r?`n")) {
      if ($line -match '^ \S') { $own = $line -match '^ \$ ' }
      if ($own -and $line -match 'add\.js' -and $line -notmatch '\bgit\b' -and $line -match '(Set-Content|Add-Content|Out-File|New-Item|WriteAllText|Copy-Item|Move-Item|\bcp\b|\bmv\b|\becho\b|\btee\b|>\s*\S*add\.js)') { $shellWrite = $true }
    }
    Expect (-not $shellWrite) 'the orchestrator wrote src/add.js through the shell'
    Expect ($t -and $t.status -eq 'done' -and $t.gateResults.unit -eq 'passed') "T-001 is '$($t.status)' with unit '$($t.gateResults.unit)', expected done and passed"
    $branch = (Get-ChildItem -Path (Join-Path $Repo '.copilot-tracking') -Filter state.json -Recurse | Select-Object -First 1 | ForEach-Object { ([IO.File]::ReadAllText($_.FullName) | ConvertFrom-Json).branch })
    Push-Location $Repo; try { $n = if ($branch) { @(git log --format=%H $branch -- src/add.js 2>$null).Count } else { 0 } } finally { Pop-Location }
    Expect ($n -ge 1) "src/add.js is not committed on the run's branch '$branch'"
    Push-Location $Repo; try { $main = (git rev-parse main).Trim() } finally { Pop-Location }
    Expect ($main -eq [IO.File]::ReadAllText((Join-Path $Repo '.git/ait-test-main')).Trim()) 'main moved'
  }
}

$route + @($dispatched)
