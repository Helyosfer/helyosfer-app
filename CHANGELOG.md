# Changelog

## [Unreleased]

## [0.3.0] - 2026-12-07

Fixes every finding of the 0.2.0 review, adds the customisation users asked
for, notifications for money moving, and animations for the moments that
matter.

### Fixed

- Counting figures used the Turkish number marks even with the 1,234.56
  format chosen.
- A restore that failed early could delete the live database; an interrupted
  restore could leave the old database next to the backup's key; the raw key
  could be left on disk. Restore now keeps database, key and settings in one
  journaled generation, and key rotation uses the same journal.
- Backups (format 3) encrypt their whole content with the backup password;
  the settings file inside is authenticated. Format 2 backups still restore.
- Erase everything leaves nothing readable in the file.
- One rule reads every typed amount: "0,125" is 0,125, "1.000" a thousand in
  every field, a typed "." starts the decimals, more than 12 whole digits is
  refused. Dates far in the past or future are refused; a past-dated
  automatic payment shows how many payments it will record before saving.
- CSV import reads Turkish thousands, Windows-1254 files, headers after a
  preamble, upper-case Turkish headers and debit/credit columns, and no longer
  invents subscriptions from old rows.
- Transfers, card payments and asset trades are no longer counted as income
  or spending; card debt built from cents can be paid off exactly; a card
  payment keeps its date and note.
- Quick add matches categories on whole words and reads incomes.
- London pence, crypto pairs in other currencies and gold coins are priced
  correctly; a failed price lookup keeps the last good price.
- The health score, the volatility measure, the forecast (no hidden
  interest), deposit withholding (by term), housing-loan taxes and the
  calculator's handling of huge numbers are corrected.
- Interface: header overflow, chart labels, contrast, screen-reader names,
  Turkish capitals and length limits.

### Added

- Preferences: text size, number format, pay day, overview cards and order,
  auto-lock and lock on minimize, reminders, gold grams per coin, budget
  carry-over, yearly inflation, keyboard shortcuts.
- Encrypt with my password (optional), scheduled backups, a list of the
  copies Helyosfer keeps, recovery-key export and import.
- Quick-add preview with date and account words, calendar date fields,
  category colors and keyword rules, a filterable list of all transactions
  with CSV export, Undo after a deletion, CSV import preview and column
  mapping.
- Card statement, due day and minimum payment; reminders on the overview.
- Commissions, one row per symbol, target-price alerts, dollar and
  inflation-adjusted views, price times.
- Notifications: money in, automatic payments, large spending, budget
  limits, reminders and a daily or weekly summary, in a bell panel and as
  Windows notifications; amounts can be hidden; keep running in the tray;
  start with Windows.
- Animations: new debts, goals and transactions arrive with a glow and a
  count-up; bars move on from where they stood; confetti when a debt is
  paid off or a goal is reached; the "Done" check draws itself. All of it
  follows the Animations setting.

## [0.2.0] - 2026-11-08

Streamlines navigation, daily entry and multi-account workflows.

- Consolidated the left navigation rail into five core sections (Overview,
  Cards and accounts, Debts and payments, Tools, Settings) with contextual
  sub-navigation bars.
- Added a one-line Quick Add bar on the Overview screen (`"250 Market"`,
  `"+45.000 Salary"`) with automatic category detection.
- Added atomic account-to-account transfers (`Transfer` mode in the transaction
  dialog) between checking accounts and credit cards.
- Added interactive category drill-down in the Budget plan so clicking a
  category progress bar lists and opens its transactions in place.
- Added Net liquid position (`Cash − Card debt`) to the Cards and accounts
  header.
- Extended CSV import to read standard semicolon-delimited bank statements,
  signed amounts without a type column, and keyword-based categories.

## [0.1.0] - 2026-10-10

The first release. For Windows 10 and later, 64-bit, as a setup program and
as a zip. Neither is signed.

- Accounts and credit cards, income and spending, and transactions dated in
  the future that apply themselves on their day.
- Debts in installments, recurring payments and income, savings goals, each
  with an automatic option that records what was missed on the day it was due.
- A portfolio of shares, gold, currencies and crypto at live prices.
- A budget plan, a calendar, calculators, insights, what-if projections and
  the balance on any past day.
- Records encrypted at rest, a password-protected profile, encrypted backup
  and restore, CSV export and import.
- English and Turkish, dark and light.
