# Starter Outlook filing rules for a job search.
# Review every line before you run it. This script creates folders and rules.
# It does not send mail. Consumer Outlook and Hotmail mailboxes
# (@hotmail.com, @outlook.com, @live.com) should save replies as drafts.
# API sends from those mailboxes often bounce with 550 5.7.501.
#
# Requires: Microsoft.Graph PowerShell, already signed in as the mailbox user.
# Example: Connect-MgGraph -Scopes "Mail.ReadWrite","MailboxSettings.ReadWrite"

$ErrorActionPreference = "Stop"

$folders = @(
    "Job Search/Notifications",
    "Job Search/Follow Ups",
    "Job Search/3rd Party"
)

foreach ($path in $folders) {
    $parts = $path.Split("/")
    $parentId = $null
    foreach ($part in $parts) {
        $existing = Get-MgUserMailFolder -UserId "me" -Filter "displayName eq '$part'" -ErrorAction SilentlyContinue |
            Where-Object { $_.ParentFolderId -eq $parentId -or $null -eq $parentId }
        if (-not $existing) {
            $params = @{ DisplayName = $part }
            if ($parentId) { $params["ParentFolderId"] = $parentId }
            $created = New-MgUserMailFolder -UserId "me" -BodyParameter $params
            $parentId = $created.Id
            Write-Host "Created folder $path piece $part"
        } else {
            $parentId = @($existing)[0].Id
            Write-Host "Folder already present: $part"
        }
    }
}

Write-Host @"
Create these inbox rules in Outlook after the folders exist.
Route automated mail to Job Search/Notifications:
  from addresses containing no-reply@ or donotreply@
  from domains myworkday.com, greenhouse-mail.io, lever.co, ashbyhq.com, smartrecruiters.com
  subject contains 'Thank you for applying'
Route mail from a university career center or other third party you named in profile.json
to Job Search/3rd Party.
Leave real recruiter replies in Job Search/Follow Ups.
Do not mark Follow Ups as read automatically.
"@
