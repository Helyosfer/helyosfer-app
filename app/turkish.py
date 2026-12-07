"""The interface in Turkish: English text as written in the code -> Turkish.

`tests/test_interface_language.py` keeps this complete: every text the
interface passes to `say`, `later` or `qsTr` has an entry here, the entry
keeps the same placeholders, and nothing here is left over from text that no
longer exists.

Words that fill a blank in a sentence ("amount", "unit price") are written
so that they read correctly inside "Lütfen ... girin".
"""

TEXT = {
    # -- pieces joined to other text --------------------------------------
    " (Error: {0})": " (Hata: {0})",
    " from today": " (bugüne göre)",
    " since then": " (o günden beri)",
    ", left out {0} that were already in the account": "; zaten hesapta olan {0} işlem atlandı",
    ", skipped {0} rows that could not be read": "; okunamayan {0} satır atlandı",
    "{0}. Net effect on the balance: {1}{2} ₺.": "{0}. Bakiyeye net etkisi: {1}{2} ₺.",

    # -- counts and amounts -----------------------------------------------
    "%1 a month": "ayda %1",
    "Installment purchases": "Taksitli alışverişler",
    "%1 still to be billed": "ekstreye yansıyacak %1",
    "next %1": "sonraki %1",
    "%1 available": "%1 kullanılabilir",
    "%1 holdings have no current price and are counted at cost":
        "%1 varlığın güncel fiyatı yok; maliyetiyle sayılıyor",
    "1 holding has no current price and is counted at cost":
        "1 varlığın güncel fiyatı yok; maliyetiyle sayılıyor",
    "%1 installments": "%1 taksit",
    "%1 is taken for %2 each month.": "%2 için her ay %1 alınır.",
    "%1 left in %2 installments": "%2 taksitte %1 kaldı",
    "%1 left in 1 installment": "1 taksitte %1 kaldı",
    "%1 of %2": "%1 / %2",
    "%1 owed": "%1 borç",
    "%1 saved of %2": "%2 hedefin %1 kadarı birikti",
    "%1 to go": "%1 kaldı",
    "%1 will be taken from the account and the debt closed.":
        "Hesaptan %1 alınır ve borç kapatılır.",
    "%1, %2 transactions": "%1, %2 işlem",
    "1 day": "1 gün",
    "{0} days": "{0} gün",
    "1 month": "1 ay",
    "{0} months": "{0} ay",
    "1 year": "1 yıl",
    "3 months": "3 ay",
    "6 months": "6 ay",
    "1 day overdue": "1 gün gecikti",
    "{0} days overdue": "{0} gün gecikti",
    "in {0} days": "{0} gün sonra",
    "today": "bugün",
    "tomorrow": "yarın",
    "Today": "Bugün",
    "1W": "1H",
    "1M": "1A",
    "1Y": "1Y",
    "past week": "son bir hafta",
    "past month": "son bir ay",
    "past year": "son bir yıl",
    "1 entry": "1 kayıt",
    "{0} entries": "{0} kayıt",
    "{0} of {1} paid": "{1} taksitin {0} tanesi ödendi",
    "{0} ₺ a month": "ayda {0} ₺",
    "{0} ₺ a month reaches it in time": "ayda {0} ₺ ile zamanında tamamlanır",
    "{0} ₺ above the usual {1} ₺": "olağan {1} ₺ tutarın {0} ₺ üstünde",
    "{0} ₺ available": "{0} ₺ kullanılabilir",
    "{0} ₺ left": "{0} ₺ kaldı",
    "{0} ₺ over": "{0} ₺ aşıldı",
    "of %1": "/ %1",
    "owed of %1": "borç; limit %1",
    "out of 100": "100 üzerinden",
    "seen {0} times": "{0} kez görüldü",
    "by {0} {1}": "son tarih {0} {1}",
    "currently %1": "şu an %1",
    "Year {0}": "{0}. yıl",

    # -- words that fill a blank ------------------------------------------
    "amount": "tutar",
    "card limit": "kart limiti",
    "charge amount": "masraf tutarı",
    "current debt": "güncel borç",
    "deposit amount": "mevduat tutarı",
    "income change": "gelir değişimi",
    "loan amount": "kredi tutarı",
    "monthly contribution": "aylık katkı",
    "monthly interest rate": "aylık faiz oranı",
    "monthly payment": "aylık taksit",
    "number of days": "gün sayısı",
    "number of installments": "taksit sayısı",
    "number of months": "ay sayısı",
    "number of years": "yıl sayısı",
    "payment day": "ödeme günü",
    "regular amount": "düzenli tutar",
    "spending change": "gider değişimi",
    "starting amount": "başlangıç tutarı",
    "target amount": "hedef tutar",
    "unit price": "birim fiyat",
    "warning level": "uyarı eşiği",
    "yearly interest rate": "yıllık faiz oranı",
    "yearly return": "yıllık getiri",
    "Enter the {0}.": "Lütfen {0} girin.",
    "The {0} is too large.": "Girilen {0} çok büyük.",
    "That date is too far in the past.": "Bu tarih çok eskide kalıyor.",
    "{0} past payments will be recorded as soon as this is saved.":
        "Kaydeder kaydetmez geçmişe ait {0} ödeme işlenecek.",
    "{0} past payments, {1} ₺ in all, will be recorded as soon as this is saved.":
        "Kaydeder kaydetmez geçmişe ait {0} ödeme, toplam {1} ₺ işlenecek.",
    "Add and record %1 payments": "Ekle ve %1 ödemeyi işle",
    "That date is too far in the future.": "Bu tarih çok ileride.",
    "The {0} cannot be negative.": "Girilen {0} negatif olamaz.",
    "Enter a valid {0}, for example 1.250,50.": "Lütfen geçerli bir {0} girin; örneğin 1.250,50.",
    "Enter the {0} as a whole number.": "Lütfen {0} için tam sayı girin.",
    "Enter the {0}, for example 3,49.": "Lütfen {0} girin; örneğin 3,49.",
    "Enter the {0} as a percentage, for example 10 or -5.":
        "Lütfen {0} için yüzde girin; örneğin 10 veya -5.",
    "The {0} must be between {1} and {2}.": "Girilen {0}, {1} ile {2} arasında olmalı.",
    "The {0} must be between -100 and 1000.": "Girilen {0}, -100 ile 1000 arasında olmalı.",
    "The {0} must be greater than 0.": "Girilen {0}, 0'dan büyük olmalı.",

    # -- navigation and section titles ------------------------------------
    "Overview": "Genel bakış",
    "Assets": "Varlıklar",
    "Cards and accounts": "Kartlar ve hesaplar",
    "Debts and payments": "Borçlar ve ödemeler",
    "Subscriptions": "Abonelikler",
    "Savings goals": "Birikim hedefleri",
    "Tools": "Araçlar",
    "Settings": "Ayarlar",
    "Light theme": "Açık tema",
    "Dark theme": "Koyu tema",
    "Lock": "Kilitle",
    "Encrypted on this device": "Bu cihazda şifreli",
    "Budget plan": "Bütçe planı",
    "Calendar": "Takvim",
    "Calculators": "Hesaplayıcılar",
    "Insights": "İçgörüler",
    "What if": "Ya şöyle olursa",
    "Past balance": "Geçmiş bakiye",
    "This section is being built.": "Bu bölüm hazırlanıyor.",

    # -- buttons and states -----------------------------------------------
    "Add": "Ekle",
    "Helyosfer is already open for this user.": "Helyosfer bu kullanıcı için zaten açık.",
    "Helyosfer could not use its data folder. Check that the disk is not full and that the folder can be written to.":
        "Helyosfer veri klasörünü kullanamadı. Diskin dolu olmadığını ve klasöre yazılabildiğini kontrol edin.",
    "Moved to savings automatically": "Birikime otomatik aktarılır",
    "Installment, taken automatically": "Taksit, otomatik alınır",
    "This is a debt payment. Its date can be changed. Removing it gives the "
    "installments back to the debt and the money back to the account.":
        "Bu bir borç ödemesi. Tarihi değiştirilebilir. Silerseniz taksitler borca, "
        "para hesaba geri döner.",
    "This is a card payment. Its date can be changed. Removing it undoes the "
    "payment on both the account and the card.":
        "Bu bir kart ödemesi. Tarihi değiştirilebilir. Silerseniz ödeme hem hesapta "
        "hem kartta geri alınır.",
    "This is an asset purchase. Its date can be changed. Removing it takes the "
    "asset out of the portfolio and returns the money.":
        "Bu bir varlık alımı. Tarihi değiştirilebilir. Silerseniz varlık portföyden "
        "çıkar, para geri döner.",
    "This is an asset sale. Its date can be changed. Removing it puts the asset "
    "back in the portfolio and takes the money out again.":
        "Bu bir varlık satışı. Tarihi değiştirilebilir. Silerseniz varlık portföye "
        "geri döner, para hesaptan çıkar.",
    "Done": "Tamamlandı",
    "Calculate": "Hesapla",
    "Cancel": "Vazgeç",
    "Choose": "Seç",
    "Close": "Kapat",
    "Compare": "Karşılaştır",
    "Continue": "Devam",
    "Delete": "Sil",
    "Delete for good": "Kalıcı olarak sil",
    "Edit": "Düzenle",
    "Export": "Dışa aktar",
    "Ignore": "Yok say",
    "Import": "İçe aktar",
    "Pay": "Öde",
    "Pay now": "Şimdi öde",
    "Pay off": "Borcu kapat",
    "Receive now": "Şimdi al",
    "Remove": "Kaldır",
    "Rename": "Yeniden adlandır",
    "Reschedule": "Tarihi değiştir",
    "Restore": "Geri yükle",
    "Save": "Kaydet",
    "Sell": "Sat",
    "Show": "Göster",
    "Skip next": "Sonrakini atla",
    "Stop": "Durdur",
    "Take back": "Geri al",
    "This is fine": "Sorun değil",
    "Track": "Takip et",
    "Turn on": "Aç",
    "Unlock": "Kilidi aç",
    "Checking…": "Denetleniyor…",
    "Creating…": "Oluşturuluyor…",
    "Deleting…": "Siliniyor…",
    "Importing…": "İçe aktarılıyor…",
    "Looking up…": "Fiyat aranıyor…",
    "Looking…": "Aranıyor…",
    "Paying…": "Ödeniyor…",
    "Saving…": "Kaydediliyor…",
    "Searching…": "Aranıyor…",
    "Selling…": "Satılıyor…",
    "Stopping…": "Durduruluyor…",
    "Updating prices…": "Fiyatlar güncelleniyor…",
    "Working…": "İşleniyor…",

    # -- sign-in and first run --------------------------------------------
    "Welcome back": "Tekrar hoş geldiniz",
    "Your records are encrypted on this device. Enter your password to open them.":
        "Kayıtlarınız bu cihazda şifreli duruyor. Açmak için şifrenizi girin.",
    "Password": "Şifre",
    "Create your password": "Şifrenizi oluşturun",
    "Choose a new password": "Yeni bir şifre belirleyin",
    "This password protects your records on this device. It is never sent anywhere, "
    "and it cannot be recovered if you forget it.":
        "Bu şifre kayıtlarınızı bu cihazda korur. Hiçbir yere gönderilmez; "
        "unutursanız kurtarılamaz.",
    "Your current password is older than today's rules. Set a stronger one to continue.":
        "Mevcut şifreniz bugünkü kurallardan eski. Devam etmek için daha güçlü bir şifre belirleyin.",
    "Repeat password": "Şifreyi yineleyin",
    "At least 12 characters, with upper and lower case letters, a digit and a symbol.":
        "En az 12 karakter; büyük ve küçük harf, rakam ve simge içermeli.",
    "Add your first account": "İlk hesabınızı ekleyin",
    "Start with the account you use most. You can add cards and other accounts later.":
        "En çok kullandığınız hesapla başlayın. Kartları ve diğer hesapları sonra ekleyebilirsiniz.",
    "Account name": "Hesap adı",
    "Main account": "Ana hesap",
    "Current balance (₺)": "Güncel bakiye (₺)",
    "Open Helyosfer": "Helyosfer'i aç",
    "Something went wrong. Try again.": "Bir sorun oluştu. Yeniden deneyin.",
    "Nothing was changed. Close this window when you are ready.":
        "Hiçbir şey değiştirilmedi. Hazır olduğunuzda bu pencereyi kapatın.",
    "Backup restored": "Yedek geri yüklendi",
    "Your records, encryption key and settings were replaced with the ones in the backup.":
        "Kayıtlarınız, şifreleme anahtarınız ve ayarlarınız yedektekilerle değiştirildi.",
    "Close Helyosfer and open it again to continue.":
        "Devam etmek için Helyosfer'i kapatıp yeniden açın.",

    # -- overview ----------------------------------------------------------
    "Search transactions, accounts and categories   Ctrl+K":
        "İşlem, hesap ve kategori ara   Ctrl+K",
    "Nothing matches.": "Eşleşen bir şey yok.",
    "Account": "Hesap",
    "Category": "Kategori",
    "Transaction": "İşlem",
    "Cash or checking": "Nakit veya vadesiz",
    "Credit card": "Kredi kartı",
    "Income category": "Gelir kategorisi",
    "Spending category": "Gider kategorisi",
    "Add transaction": "İşlem ekle",
    "Quick add (e.g. 250 Groceries or +5000 Salary)   Enter":
        "Hızlı ekle (örn. 250 Market veya +5000 Maaş)   Enter",
    "Total balance": "Toplam bakiye",
    "No history for this period yet": "Bu dönem için henüz geçmiş yok",
    "Not enough history to draw yet": "Çizmek için henüz yeterli geçmiş yok",
    "Income": "Gelir",
    "Spending": "Gider",
    "Transfer": "Transfer",
    "Net": "Net",
    "Coming up": "Yaklaşanlar",
    "Pending transaction": "Bekleyen işlem",
    "Taken automatically": "Otomatik alınır",
    "Pay by hand": "Elle ödenir",
    "Recent transactions": "Son işlemler",
    "Transactions you add will appear here.": "Eklediğiniz işlemler burada görünür.",
    "Unreadable record": "Okunamayan kayıt",
    "The overview could not be loaded.": "Genel bakış yüklenemedi.",

    # -- transaction form --------------------------------------------------
    "Edit transaction": "İşlemi düzenle",
    "Amount (₺)": "Tutar (₺)",
    "Choose an account": "Hesap seçin",
    "Choose a category": "Kategori seçin",
    "Choose an account.": "Bir hesap seçin.",
    "Choose a category.": "Bir kategori seçin.",
    "Choose two different accounts.": "İki farklı hesap seçin.",
    "Installments": "Taksit",
    "Single payment": "Tek çekim",
    "Description (optional)": "Açıklama (isteğe bağlı)",
    "Date": "Tarih",
    "DD.MM.YYYY": "GG.AA.YYYY",
    "A future date is saved as a pending transaction and applied on that day.":
        "İleri tarihli işlem bekleyen işlem olarak kaydedilir ve o gün uygulanır.",
    "Enter the date as DD.MM.YYYY, for example 08.10.2026.":
        "Tarihi GG.AA.YYYY biçiminde girin; örneğin 08.10.2026.",
    "This could not be saved. Check the values and try again.":
        "Kaydedilemedi. Değerleri kontrol edip yeniden deneyin.",

    # -- cards and accounts ------------------------------------------------
    "Cash and checking": "Nakit ve vadesiz",
    "Card debt": "Kart borcu",
    "Add account": "Hesap ekle",
    "No accounts yet. Add the account you use most to get started.":
        "Henüz hesap yok. Başlamak için en çok kullandığınız hesabı ekleyin.",
    "No transactions yet.": "Henüz işlem yok.",
    "Freeze": "Dondur",
    "Frozen": "Donduruldu",
    "Card limit": "Kart limiti",
    "Available": "Kullanılabilir",
    "Online payments": "İnternet alışverişi",
    "Pay debt": "Borç öde",
    "Delete card": "Kartı sil",
    "statement on day %1": "hesap kesim günü %1",
    "Accounts could not be loaded.": "Hesaplar yüklenemedi.",
    "Card name": "Kart adı",
    "Current debt (₺)": "Güncel borç (₺)",
    "Card limit (₺)": "Kart limiti (₺)",
    "Statement day": "Hesap kesim günü",
    "Card number (optional)": "Kart numarası (isteğe bağlı)",
    "Used only to show the last four digits": "Yalnızca son dört haneyi göstermek için",
    "Only the last four digits and the card network are kept. The full number is never stored.":
        "Yalnızca son dört hane ve kart ağı tutulur. Numaranın tamamı hiçbir zaman saklanmaz.",
    "Enter the full card number, or leave it empty.":
        "Kart numarasının tamamını girin ya da boş bırakın.",
    "Pay card debt": "Kart borcunu öde",
    "Pay from": "Ödenecek hesap",
    "Choose the account to pay from.": "Ödemenin yapılacağı hesabı seçin.",
    "The payment cannot exceed the current debt of {0} ₺.":
        "Ödeme, {0} ₺ olan güncel borcu aşamaz.",
    "Delete %1?": "%1 silinsin mi?",
    "The card, its transactions and its installment plans are removed. This cannot be undone.":
        "Kart, işlemleri ve taksit planları silinir. Bu işlem geri alınamaz.",

    # -- debts and payments --------------------------------------------------
    "Total owed": "Toplam borç",
    "Due each month": "Aylık ödeme",
    "Add debt": "Borç ekle",
    "Debts": "Borçlar",
    "No active debts. Loans and installment debts you add appear here.":
        "Etkin borç yok. Eklediğiniz krediler ve taksitli borçlar burada görünür.",
    "automatic on day %1": "her ayın %1. günü otomatik",
    "Pay automatically": "Otomatik öde",
    "Automatic: on": "Otomatik: açık",
    "Automatic: off": "Otomatik: kapalı",
    "Pending transactions": "Bekleyen işlemler",
    "Nothing is waiting. Transactions saved with a future date appear here until that day.":
        "Bekleyen bir şey yok. İleri tarihli kaydedilen işlemler o güne kadar burada görünür.",
    "This list could not be loaded.": "Liste yüklenemedi.",
    "A loan or any debt paid in fixed monthly installments.":
        "Sabit aylık taksitlerle ödenen bir kredi ya da herhangi bir borç.",
    "Name": "Ad",
    "Car loan": "Taşıt kredisi",
    "Monthly payment (₺)": "Aylık taksit (₺)",
    "Months": "Ay",
    "Pay automatically each month": "Her ay otomatik öde",
    "On day": "Ayın günü",
    "The first automatic installment is the next one. Each is recorded on its day, "
    "even if Helyosfer is opened later.":
        "İlk otomatik taksit bir sonraki taksittir. Helyosfer daha sonra açılsa bile her taksit "
        "kendi gününe kaydedilir.",
    "Each automatic payment is recorded on its due day, even if Helyosfer is opened later. "
    "A date in the past records every payment since then.":
        "Her otomatik ödeme, Helyosfer daha sonra açılsa bile kendi vade gününe kaydedilir. "
        "Geçmiş bir tarih, o günden bugüne tüm ödemeleri kaydeder.",
    "automatic on day %1 from %2": "her ayın %1. günü %2 hesabından otomatik",
    "Pay installments": "Taksit öde",
    "Pay off this debt": "Bu borcu kapat",
    "Installments to pay (1–%1)": "Ödenecek taksit sayısı (1–%1)",
    "Each installment is %1.": "Her taksit %1.",
    "Enter how many installments to pay.": "Kaç taksit ödeneceğini girin.",
    "Installments left": "Kalan taksit",
    "Day of the month (1–31)": "Ayın günü (1–31)",
    "New date": "Yeni tarih",
    "Choose a date after today.": "Bugünden sonraki bir tarih seçin.",

    # -- subscriptions ------------------------------------------------------
    "Recurring cost per month": "Aylık tekrarlayan gider",
    "Active": "Etkin",
    "Add recurring payment": "Tekrarlayan ödeme ekle",
    "Subscriptions and recurring payments": "Abonelikler ve tekrarlayan ödemeler",
    "Nothing recurring yet. Subscriptions are also picked up automatically from card spending.":
        "Henüz tekrarlayan bir şey yok. Abonelikler kart harcamalarından da kendiliğinden yakalanır.",
    "automatic": "otomatik",
    "manual": "elle",
    "Change amount": "Tutarı değiştir",
    "New amount (₺)": "Yeni tutar (₺)",
    "Payment": "Ödeme",
    "Music subscription": "Müzik aboneliği",
    "Salary": "Maaş",
    "Repeats": "Tekrar",
    "Weekly": "Haftalık",
    "Every two weeks": "İki haftada bir",
    "Monthly": "Aylık",
    "Every three months": "Üç ayda bir",
    "Yearly": "Yıllık",
    "Irregular": "Düzensiz",
    "Next due": "Sonraki vade",
    "Add to the account automatically when due": "Vadesi gelince hesaba otomatik ekle",
    "Take from the account automatically when due": "Vadesi gelince hesaptan otomatik al",
    "Enter a name.": "Bir ad girin.",
    "This payment is no longer active.": "Bu ödeme artık etkin değil.",
    "Stop %1?": "%1 durdurulsun mu?",
    "It will no longer be charged or shown here. Past transactions stay as they are.":
        "Artık tahsil edilmez ve burada görünmez. Geçmiş işlemler olduğu gibi kalır.",
    "Add this month's %1 back to the account": "Bu ayın %1 tutarını hesaba geri ekle",

    # -- savings goals --------------------------------------------------------
    "Saved in goals": "Hedeflerde biriken",
    "Total target": "Toplam hedef",
    "New goal": "Yeni hedef",
    "Money you move into a goal is set aside from your accounts until you take it back.":
        "Bir hedefe aktardığınız para, geri alana kadar hesaplarınızdan ayrı tutulur.",
    "No goals yet. Create one to set money aside for something specific.":
        "Henüz hedef yok. Belirli bir şey için para ayırmak üzere bir hedef oluşturun.",
    "Reached": "Tamamlandı",
    "Nothing left to save.": "Biriktirilecek bir şey kalmadı.",
    "Add money": "Para ekle",
    "Save automatically": "Otomatik biriktir",
    "Change automatic saving": "Otomatik birikimi değiştir",
    "Automatic: %1": "Otomatik: %1",
    "{0} ₺ on day {1} of each month, from {2}": "her ayın {1}. günü {0} ₺, {2} hesabından",
    "Save for %1 automatically": "%1 için otomatik biriktir",
    "The amount moves from the account into the goal once a month, the next time you open "
    "Helyosfer on or after that day. A month the account cannot cover is skipped.":
        "Tutar ayda bir kez, o gün ya da sonrasında Helyosfer'i ilk açtığınızda hesaptan hedefe "
        "aktarılır. Hesabın karşılayamadığı ay atlanır.",
    "Amount each month (₺)": "Aylık tutar (₺)",
    "Turn off": "Otomatiği kapat",
    "day of the month": "ayın günü",
    "Delete goal": "Hedefi sil",
    "The target date has passed": "Hedef tarihi geçti",
    "New savings goal": "Yeni birikim hedefi",
    "Holiday fund": "Tatil birikimi",
    "Target amount (₺)": "Hedef tutar (₺)",
    "Target date (optional)": "Hedef tarihi (isteğe bağlı)",
    "Create goal": "Hedef oluştur",
    "Enter a name for the goal.": "Hedef için bir ad girin.",
    "Choose a target date after today.": "Bugünden sonraki bir hedef tarihi seçin.",
    "Add to %1": "%1 hedefine ekle",
    "Take from %1": "%1 hedefinden al",
    "The %1 saved in it goes back to the account you choose.":
        "İçinde biriken %1, seçtiğiniz hesaba geri döner.",
    "This goal holds no money. Deleting it cannot be undone.":
        "Bu hedefte para yok. Silme işlemi geri alınamaz.",
    "Take from": "Alınacak hesap",
    "Return to": "Geri dönecek hesap",
    "Add the money to": "Paranın ekleneceği hesap",
    "Choose the account that receives the saved money.":
        "Biriken paranın döneceği hesabı seçin.",

    # -- assets -----------------------------------------------------------------
    "Portfolio value": "Portföy değeri",
    "Cost": "Maliyet",
    "Profit or loss": "Kâr veya zarar",
    "Add asset": "Varlık ekle",
    "Refresh prices": "Fiyatları yenile",
    "Holding": "Varlık",
    "Quantity": "Adet",
    "Unit cost": "Birim maliyet",
    "Price": "Fiyat",
    "Value": "Değer",
    "No assets yet. Add shares, gold, currency or crypto to follow their value.":
        "Henüz varlık yok. Değerini izlemek için hisse, altın, döviz ya da kripto ekleyin.",
    "No price": "Fiyat yok",
    "Purchases and sales": "Alımlar ve satışlar",
    "Your assets could not be loaded.": "Varlıklarınız yüklenemedi.",
    "Record something you bought. Prices are entered and shown in lira.":
        "Satın aldığınız bir şeyi kaydedin. Fiyatlar lira olarak girilir ve gösterilir.",
    "Kind": "Tür",
    "Symbol": "Sembol",
    "Type of gold": "Altın türü",
    "Gram gold": "Gram altın",
    "Quarter gold coin": "Çeyrek altın",
    "Half gold coin": "Yarım altın",
    "Full gold coin": "Tam altın",
    "Ounce of gold": "Ons altın",
    "Name (optional)": "Ad (isteğe bağlı)",
    "Shown in your list instead of the symbol": "Listenizde sembol yerine gösterilir",
    "Unit price (₺)": "Birim fiyat (₺)",
    "Current price": "Güncel fiyat",
    "Take the cost from an account": "Tutarı bir hesaptan düş",
    "Enter a symbol first.": "Önce bir sembol girin.",
    "No price was found for this symbol. You can still enter one yourself.":
        "Bu sembol için fiyat bulunamadı. Fiyatı kendiniz de girebilirsiniz.",
    "Choose the kind of asset.": "Varlık türünü seçin.",
    "Enter the symbol.": "Sembolü girin.",
    "Enter a valid quantity, for example 2 or 0,5.": "Geçerli bir adet girin; örneğin 2 veya 0,5.",
    "The quantity must be greater than 0.": "Adet 0'dan büyük olmalı.",
    "Sell %1": "%1 sat",
    "You hold %1, bought at %2 each.": "Elinizde %1 var; birim maliyeti %2.",
    "Quantity to sell": "Satılacak adet",
    "Add to account": "Eklenecek hesap",
    "Choose the account that receives the money.": "Paranın ekleneceği hesabı seçin.",

    # -- budget plan --------------------------------------------------------------
    "Previous month": "Önceki ay",
    "Next month": "Sonraki ay",
    "Copy to the rest of the year": "Yılın kalanına kopyala",
    "Add plan item": "Plan kalemi ekle",
    "Edit plan item": "Plan kalemini düzenle",
    "Planned income": "Planlanan gelir",
    "Planned spending": "Planlanan gider",
    "Reserved for recurring payments": "Tekrarlayan ödemelere ayrılan",
    "Left to plan": "Planlanabilir kalan",
    "Spending against the plan": "Plana göre giderler",
    "Plan items": "Plan kalemleri",
    "Nothing planned for this month. Add your expected income and the spending you want to cap.":
        "Bu ay için plan yok. Beklediğiniz geliri ve sınırlamak istediğiniz harcamaları ekleyin.",
    "No category": "Kategorisiz",
    "every month": "her ay",
    "carries over": "devreder",
    "left out of this month": "bu ay yok",
    "Bring back": "Geri getir",
    "carried over": "devredildi",
    "overspent last month": "geçen ay aşıldı",
    "Copied {0} items to the rest of {1}.": "{0} kalem {1} yılının kalanına kopyalandı.",
    "The rest of the year already has these items.": "Yılın kalanında bu kalemler zaten var.",
    "This item repeats every month. Your change applies to %1 only.":
        "Bu kalem her ay tekrarlanıyor. Değişikliğiniz yalnızca %1 için geçerli olur.",
    "For %1. Give spending a category to track it against what you actually spend.":
        "%1 için. Harcamayı gerçek harcamanızla karşılaştırmak için bir kategori verin.",
    "Groceries": "Market",
    "Category (optional)": "Kategori (isteğe bağlı)",
    "Use this for every month": "Her ay için kullan",
    "Change the following months as well": "Sonraki ayları da değiştir",
    "Every month": "Her ay",
    "From %1 on": "%1 ve sonrası",
    "Only %1": "Yalnızca %1",
    "This item repeats every month. It is left out of %1 and stays in every other month. You can bring it back from that month's list.":
        "Bu kalem her ay tekrarlanıyor. Yalnızca %1 ayından çıkarılır, diğer aylarda kalır."
        " O ayın listesinden geri getirebilirsiniz.",
    "This item repeats every month. It is removed from %1 on and stays in the months before.":
        "Bu kalem her ay tekrarlanıyor. %1 ve sonraki aylardan kaldırılır, önceki aylarda kalır.",
    "This item repeats every month. It is removed from every month, the past ones included.":
        "Bu kalem her ay tekrarlanıyor. Geçmiş aylar dahil her aydan kaldırılır.",
    "This item repeats every month. Your change applies from %1 on.":
        "Bu kalem her ay tekrarlanıyor. Değişikliğiniz %1 ve sonraki aylar için geçerli olur.",
    "Carry what is left into next month": "Kalanı sonraki aya devret",
    "Warn at (%)": "Uyarı eşiği (%)",

    # -- calendar -------------------------------------------------------------------
    "Mon": "Pzt",
    "Tue": "Sal",
    "Wed": "Çar",
    "Thu": "Per",
    "Fri": "Cum",
    "Sat": "Cmt",
    "Sun": "Paz",
    "The small number is how many transactions that day has.":
        "Küçük sayı, o gündeki işlem sayısıdır.",
    "No transactions on this day.": "Bu günde işlem yok.",

    # -- calculators -------------------------------------------------------------------
    "Loan": "Kredi",
    "Deposit interest": "Mevduat faizi",
    "Compound growth": "Bileşik getiri",
    "Time to a goal": "Hedefe kalan süre",
    "Calculator": "Hesap makinesi",
    "Monthly installment and total cost of a fixed-rate loan.":
        "Sabit faizli bir kredinin aylık taksiti ve toplam maliyeti.",
    "Loan amount (₺)": "Kredi tutarı (₺)",
    "Monthly interest (%)": "Aylık faiz (%)",
    "Include KKDF and BSMV (15 % each on the interest)":
        "KKDF ve BSMV dahil (faizin %15'i kadar her biri)",
    "Include bank fees and my own charges": "Banka masraflarını ve kendi masraflarımı dahil et",
    "Kind of loan": "Kredi türü",
    "Consumer (up to 36 months)": "İhtiyaç (en çok 36 ay)",
    "Vehicle (up to 48 months)": "Taşıt (en çok 48 ay)",
    "Housing (up to 120 months)": "Konut (en çok 120 ay)",
    "An allocation fee (0,5 % plus tax) and life insurance (about 0,8 %) are deducted up front. "
    "Add anything else the bank charges below.":
        "Tahsis ücreti (%0,5 ve vergisi) ile hayat sigortası (yaklaşık %0,8) peşin kesilir. "
        "Bankanın aldığı diğer masrafları aşağıya ekleyin.",
    "Charge": "Masraf",
    "Appraisal fee": "Ekspertiz ücreti",
    "Spread over months": "Aylara yayılsın",
    "Add charge": "Masraf ekle",
    "once, up front": "bir kez, peşin",
    "spread over {0} months": "{0} aya yayılmış",
    "Enter a name for the charge.": "Masraf için bir ad girin.",
    "Monthly installment": "Aylık taksit",
    "Total repaid": "Toplam geri ödeme",
    "Cost of borrowing": "Kredinin maliyeti",
    "Cost with all charges": "Tüm masraflarla maliyet",
    "Cash you receive": "Elinize geçen tutar",
    "Deducted up front": "Peşin kesilenler",
    "Allocation fee (with tax)": "Tahsis ücreti (vergi dahil)",
    "Life insurance (estimate)": "Hayat sigortası (tahmini)",
    "Add this loan to your debts as": "Bu krediyi borçlarınıza şu adla ekleyin",
    "Add to debts": "Borçlara ekle",
    "Save schedule as PDF": "Planı PDF olarak kaydet",
    "Save repayment schedule": "Ödeme planını kaydet",
    "Enter a name for the debt.": "Borç için bir ad girin.",
    "Added to your debts.": "Borçlarınıza eklendi.",
    "Saved {0}.": "{0} kaydedildi.",
    "Repayment schedule": "Ödeme planı",
    "Loan repayment schedule": "Kredi ödeme planı",
    "Loan amount": "Kredi tutarı",
    "Total deducted": "Toplam kesinti",
    "Month": "Ay",
    "Installment": "Taksit",
    "Extra charges": "Ek masraflar",
    "Total": "Toplam",
    "Principal": "Anapara",
    "Interest and tax": "Faiz ve vergi",
    "Remaining": "Kalan",
    "What a term deposit pays after withholding tax. The rate follows the term; type another if it has changed.":
        "Vadeli mevduatın stopaj sonrası getirisi. Oran vadeye göre gelir; değiştiyse kendiniz yazın.",
    "Deposit (₺)": "Mevduat (₺)",
    "Yearly interest (%)": "Yıllık faiz (%)",
    "Days": "Gün",
    "Interest after tax": "Vergi sonrası faiz",
    "At maturity": "Vade sonunda",
    "Withholding tax ({0} %)": "Stopaj (%{0})",
    "Withholding (%)": "Stopaj (%)",
    "withholding rate": "stopaj oranı",
    "How a starting amount grows at a yearly return, with an optional monthly contribution.":
        "Bir başlangıç tutarının yıllık getiriyle, isteğe bağlı aylık katkıyla nasıl büyüdüğü.",
    "Starting amount (₺)": "Başlangıç tutarı (₺)",
    "Yearly return (%)": "Yıllık getiri (%)",
    "Years": "Yıl",
    "Monthly contribution (₺, optional)": "Aylık katkı (₺, isteğe bağlı)",
    "You put in": "Yatırdığınız",
    "Growth": "Getiri",
    "Final value": "Son değer",
    "How long regular saving takes to reach an amount. The result can become a savings goal.":
        "Düzenli birikimle bir tutara ne kadar sürede ulaşılır. Sonuç bir birikim hedefine dönüştürülebilir.",
    "Amount saved each time (₺)": "Her seferinde biriktirilen tutar (₺)",
    "Every month": "Her ay",
    "Every day": "Her gün",
    "Time needed": "Gereken süre",
    "Reached around": "Yaklaşık ulaşma tarihi",
    "Create a savings goal named": "Şu adla bir birikim hedefi oluştur",
    "Added to your savings goals.": "Birikim hedeflerinize eklendi.",
    "Type an expression and press Enter. You can use + − × ÷, brackets, ^ for powers, and sqrt( ).":
        "Bir ifade yazıp Enter'a basın. + − × ÷, parantez, üs için ^ ve sqrt( ) kullanabilirsiniz.",
    "Expression": "İfade",
    "This cannot be calculated. Check the expression.": "Bu hesaplanamıyor. İfadeyi kontrol edin.",

    # -- insights ------------------------------------------------------------------------
    "Financial health": "Finansal sağlık",
    "Not enough income and spending recorded yet to score your finances.":
        "Puan vermek için henüz yeterli gelir ve harcama kaydı yok.",
    "Based on the last {0} days.": "Son {0} güne göre.",
    "Savings rate": "Birikim oranı",
    "half of the score": "puanın yarısı",
    "Debt payments to income": "Borç ödemelerinin gelire oranı",
    "30 % of the score": "puanın %30'u",
    "Spending volatility": "Harcama dalgalanması",
    "20 % of the score": "puanın %20'si",
    "Month-end forecast": "Ay sonu tahmini",
    "A month-end forecast needs about three months of history; {0} days are recorded so far.":
        "Ay sonu tahmini için yaklaşık üç aylık geçmiş gerekir; şu ana kadar {0} gün kayıtlı.",
    "{0} days left in the month, at your average daily income and spending.":
        "Ayın bitmesine {0} gün var; ortalama günlük gelir ve harcamanıza göre.",
    "Unusual spending": "Olağandışı harcama",
    "Nothing stands out from your usual spending in the last 90 days.":
        "Son 90 günde olağan harcamanızdan sapan bir şey yok.",
    "Payments that look recurring": "Tekrarlıyor gibi görünen ödemeler",
    "No repeating payments were found that you are not already tracking.":
        "Henüz takip etmediğiniz tekrarlayan bir ödeme bulunamadı.",
    "Add an account first.": "Önce bir hesap ekleyin.",
    "This pattern is no longer detected.": "Bu düzen artık algılanmıyor.",

    # -- what if --------------------------------------------------------------------------
    "Compare where your balance is heading with a change you are considering. Nothing here is saved.":
        "Bakiyenizin gidişini düşündüğünüz bir değişiklikle karşılaştırın. Burada hiçbir şey kaydedilmez.",
    "Income change (%)": "Gelir değişimi (%)",
    "Spending change (%)": "Gider değişimi (%)",
    "One-time amount (₺, minus to spend)": "Tek seferlik tutar (₺, harcama için eksi)",
    "Over": "Süre",
    "As things are": "Mevcut gidiş",
    "With the change": "Değişiklikle",
    "Difference": "Fark",
    "The brighter line is the change; the fainter one is how things are now.":
        "Parlak çizgi değişikliği, soluk çizgi mevcut gidişi gösterir.",
    "With this change the balance drops below zero at some point in the period.":
        "Bu değişiklikle bakiye dönem içinde bir noktada sıfırın altına düşüyor.",
    "Based on your last 30 days: about {0} ₺ in and {1} ₺ out a month.":
        "Son 30 gününüze göre: ayda yaklaşık {0} ₺ giriş ve {1} ₺ çıkış.",
    "Enter a valid one-time amount, for example 5.000 or -2.500.":
        "Geçerli bir tek seferlik tutar girin; örneğin 5.000 veya -2.500.",

    # -- past balance -----------------------------------------------------------------------
    "What your accounts held at the end of a past day, and what has moved the balance since.":
        "Geçmiş bir günün sonunda hesaplarınızda ne vardı ve o günden beri bakiyeyi ne değiştirdi.",
    "In accounts on %1": "%1 tarihinde hesaplarda",
    "In savings goals": "Birikim hedeflerinde",
    "Nothing has moved the balance since that day.": "O günden beri bakiyeyi değiştiren bir şey olmadı.",
    "Choose today or an earlier date.": "Bugünü ya da daha önceki bir tarihi seçin.",
    "There are no records that far back. Balances are known from the day your first "
    "account was added.":
        "O kadar geriye ait kayıt yok. Bakiyeler ilk hesabınızın eklendiği günden itibaren bilinir.",
    "Transactions": "İşlemler",
    "Opening balances": "Açılış bakiyeleri",
    "Card payments": "Kart ödemeleri",
    "Debt payments": "Borç ödemeleri",
    "Moved into savings goals": "Birikim hedeflerine aktarılan",
    "Taken back from savings goals": "Birikim hedeflerinden geri alınan",
    "Savings goals opened": "Açılan birikim hedefleri",
    "Asset purchases": "Varlık alımları",
    "Asset sales": "Varlık satışları",

    # -- settings ---------------------------------------------------------------------------
    "Appearance": "Görünüm",
    "Applies immediately and is remembered on this device.":
        "Hemen uygulanır ve bu cihazda hatırlanır.",
    "Language": "Dil",
    "Animations": "Animasyonlar",
    "Turn off to make every change immediate.": "Kapatınca her değişiklik anında olur.",
    "Amounts and dates are written the same way in both.":
        "Tutarlar ve tarihler iki dilde de aynı biçimde yazılır.",
    "Security": "Güvenlik",
    "You will be asked to sign in again after changing it.":
        "Değiştirdikten sonra yeniden giriş yapmanız istenir.",
    "Change password": "Şifreyi değiştir",
    "Current password": "Mevcut şifre",
    "New password": "Yeni şifre",
    "Repeat new password": "Yeni şifreyi yineleyin",
    "Encryption key": "Şifreleme anahtarı",
    "Protected by %1.": "%1 ile korunuyor.",
    "Backup": "Yedek",
    "Create a backup": "Yedek oluştur",
    "One encrypted file with your records, the encryption key and your settings. "
    "It is protected by a separate backup password.":
        "Kayıtlarınızı, şifreleme anahtarını ve ayarlarınızı içeren tek bir şifreli dosya. "
        "Ayrı bir yedek şifresiyle korunur.",
    "Create backup": "Yedek oluştur",
    "Choose a password for this backup file. It is separate from your sign-in password "
    "and cannot be recovered.":
        "Bu yedek dosyası için bir şifre belirleyin. Giriş şifrenizden ayrıdır ve kurtarılamaz.",
    "Backup password (at least 12 characters)": "Yedek şifresi (en az 12 karakter)",
    "Repeat backup password": "Yedek şifresini yineleyin",
    "Choose where to save": "Kaydedilecek yeri seç",
    "Save backup": "Yedeği kaydet",
    "Helyosfer backup": "Helyosfer yedeği",
    "All files": "Tüm dosyalar",
    "The backup password must be at least 12 characters.": "Yedek şifresi en az 12 karakter olmalı.",
    "The two backup passwords do not match.": "İki yedek şifresi aynı değil.",
    "Backup saved to {0}. Keep its password safe: without it the backup cannot be opened.":
        "Yedek {0} dosyasına kaydedildi. Şifresini iyi saklayın: onsuz yedek açılamaz.",
    "Restore from a backup": "Yedekten geri yükle",
    "Replaces everything on this device with the backup's contents. A safety copy of the "
    "current state is kept next to your data.":
        "Bu cihazdaki her şeyi yedeğin içeriğiyle değiştirir. Mevcut durumun bir güvenlik "
        "kopyası verilerinizin yanında tutulur.",
    "Choose a backup to restore": "Geri yüklenecek yedeği seçin",
    "Restore this backup?": "Bu yedek geri yüklensin mi?",
    "Everything on this device is replaced, then Helyosfer closes so it can start from "
    "the restored data.":
        "Bu cihazdaki her şey değiştirilir; ardından Helyosfer, geri yüklenen veriyle "
        "başlayabilmek için kapanır.",
    "Backup password": "Yedek şifresi",
    "This backup could not be restored. Check the backup password and that the file is a "
    "Helyosfer backup.":
        "Bu yedek geri yüklenemedi. Yedek şifresini ve dosyanın bir Helyosfer yedeği olduğunu "
        "kontrol edin.",
    "Import and export": "İçe ve dışa aktarma",
    "Export to CSV": "CSV'ye aktar",
    "Transactions, assets, debts and recurring payments in one spreadsheet file. "
    "The file is not encrypted.":
        "İşlemler, varlıklar, borçlar ve tekrarlayan ödemeler tek bir tablo dosyasında. "
        "Dosya şifreli değildir.",
    "Exported {0} rows to {1}. The file is not encrypted; store it carefully.":
        "{0} satır {1} dosyasına aktarıldı. Dosya şifreli değil; dikkatle saklayın.",
    "Import transactions from CSV": "CSV'den işlem aktar",
    "Adds the transactions in a CSV file to one of your accounts. Rows that cannot be read "
    "are skipped.":
        "Bir CSV dosyasındaki işlemleri hesaplarınızdan birine ekler. Okunamayan satırlar atlanır.",
    "Choose a CSV file": "Bir CSV dosyası seçin",
    "Import transactions": "İşlemleri içe aktar",
    "Choose the account the transactions belong to.": "İşlemlerin ait olduğu hesabı seçin.",
    "Imported {0} transactions": "{0} işlem içe aktarıldı",
    "This file could not be read. Choose a CSV file exported from Helyosfer.":
        "Bu dosya okunamadı. Helyosfer'den dışa aktarılmış bir CSV dosyası seçin.",
    "The file could not be saved there. Choose another location.":
        "Dosya oraya kaydedilemedi. Başka bir konum seçin.",
    "Choose a file first.": "Önce bir dosya seçin.",
    "Categories": "Kategoriler",
    "Essential categories are counted as needs in summaries and the health score; "
    "the rest as extras.":
        "Temel kategoriler özetlerde ve sağlık puanında ihtiyaç sayılır; diğerleri ek harcama.",
    "Essential": "Temel",
    "New spending category": "Yeni gider kategorisi",
    "New income category": "Yeni gelir kategorisi",
    "Add category": "Kategori ekle",
    "Rename category": "Kategoriyi yeniden adlandır",
    "Remove %1?": "%1 kaldırılsın mı?",
    "Transactions, plan items and recurring payments are filed under it. Choose the category "
    "that takes them over.":
        "Altında işlemler, plan kalemleri ve tekrarlayan ödemeler var. Bunları devralacak "
        "kategoriyi seçin.",
    "Move its records to": "Kayıtların taşınacağı kategori",
    "Move and remove": "Taşı ve kaldır",
    "Choose the category that takes over its records.":
        "Kayıtları devralacak kategoriyi seçin.",
    "Everything filed under it moves to the new name.":
        "Altındaki her şey yeni ada taşınır.",
    "Danger zone": "Tehlikeli bölge",
    "Delete all data": "Tüm verileri sil",
    "Erases every account, transaction, debt and setting, and your password. "
    "This cannot be undone; create a backup first.":
        "Tüm hesapları, işlemleri, borçları, ayarları ve şifrenizi siler. "
        "Geri alınamaz; önce bir yedek oluşturun.",
    "Delete everything": "Her şeyi sil",
    "Delete all data?": "Tüm veriler silinsin mi?",
    "Every account, transaction, debt, recurring payment and your password are erased "
    "from this device. This cannot be undone.":
        "Tüm hesaplar, işlemler, borçlar, tekrarlayan ödemeler ve şifreniz bu cihazdan silinir. "
        "Bu işlem geri alınamaz.",
    "Type %1 to confirm": "Onaylamak için %1 yazın",
    "Type {0} to confirm.": "Onaylamak için {0} yazın.",
    "DELETE": "SİL",
    "About": "Hakkında",
    "Questions, feedback and bug reports: %1": "Sorular, geri bildirim ve hata bildirimleri: %1",
    "Where your data is kept": "Verilerinizin tutulduğu yer",
    "Net liquid position": "Net likit durum",
    "Click a category to see its transactions": "İşlemlerini görmek için bir kategoriye tıklayın",
    "No transactions in this category yet.": "Bu kategoride henüz işlem yok.",

    # -- preferences -------------------------------------------------------
    "Budget left this month":
        "Bu ay kalan bütçe",
    "%1 spent of %2 planned":
        "Planlanan %2 bütçenin %1 kadarı harcandı",
    "Next pay day":
        "Sonraki maaş günü",
    "Free to spend until then":
        "O güne kadar harcanabilir",
    "A day":
        "Günlük",
    "Text size":
        "Yazı boyutu",
    "Makes every text in the application larger.":
        "Uygulamadaki bütün yazıları büyütür.",
    "Number format":
        "Sayı biçimi",
    "How amounts are written and typed. Either mark starts the decimals when you type.":
        "Tutarların nasıl yazıldığı ve girildiği. Yazarken iki işaretten biri de küsuratı başlatır.",
    "Pay day":
        "Maaş günü",
    "The day your month starts. The overview's month, the month-end forecast and the pay-day card follow it.":
        "Ayınızın başladığı gün. Genel bakıştaki ay, ay sonu tahmini ve maaş günü kartı buna göre hesaplanır.",
    "Opens on":
        "Açılışta gösterilen dönem",
    "The period the overview shows first.":
        "Genel bakışın ilk gösterdiği dönem.",
    "Cards on the overview, in this order. Turn one off to hide it.":
        "Genel bakıştaki kartlar, bu sırayla. Gizlemek için kapatın.",
    "Move up":
        "Yukarı taşı",
    "Move down":
        "Aşağı taşı",
    "Lock automatically":
        "Otomatik kilitle",
    "Locks Helyosfer when it has not been used for a while.":
        "Bir süre kullanılmadığında Helyosfer'i kilitler.",
    "Lock when minimized":
        "Simge durumuna küçültülünce kilitle",
    "Locks as soon as the window is minimized or Windows is locked.":
        "Pencere küçültüldüğü ya da Windows kilitlendiği anda kilitler.",
    "Reminders":
        "Hatırlatıcılar",
    "Remind me of what falls due":
        "Vadesi gelenleri hatırlat",
    "A notice when Helyosfer opens, and while it is open, for payments, card statements and goals falling behind.":
        "Helyosfer açılırken ve açıkken ödemeler, kart ekstreleri ve geride kalan hedefler için bildirim.",
    "How many days before":
        "Kaç gün önce",
    "Investments and planning":
        "Yatırım ve planlama",
    "Gold in a coin (grams of 24 carat)":
        "Sikkedeki altın (24 ayar gram)",
    "Quarter, half and full coins are priced at the gram price times these. Change them to match what your jeweller pays.":
        "Çeyrek, yarım ve tam altın gram fiyatının bu katsayılarla çarpımıyla fiyatlanır. Kuyumcunuzun fiyatına uydurmak için değiştirin.",
    "Quarter":
        "Çeyrek",
    "Half":
        "Yarım",
    "Full":
        "Tam",
    "Reset":
        "Sıfırla",
    "Carry unused budget over":
        "Kalan bütçeyi sonraki aya aktar",
    "What is left of a category's plan is added to the next month's plan, and an overspend is taken from it.":
        "Bir kategoride harcanmayan tutar sonraki ayın planına eklenir, aşılan tutar ondan düşülür.",
    "{0} of {1}":
        "{1} hedefin {0} kadarı",
    "Balance and chart":
        "Bakiye ve grafik",
    "Days to pay day":
        "Maaş gününe kalan",
    "Off":
        "Kapalı",
    "Every week":
        "Her hafta",
    "Normal":
        "Olağan",
    "Large":
        "Büyük",
    "Larger":
        "Daha büyük",
    "That setting could not be saved.":
        "Bu ayar kaydedilemedi.",
    "Never":
        "Hiçbir zaman",
    "After 1 minute":
        "1 dakika sonra",
    "After {0} minutes":
        "{0} dakika sonra",
    "Enter the grams of gold as a number, for example 1,604.":
        "Gram altın miktarını sayı olarak girin; örneğin 1,604.",

    # -- shortcuts ---------------------------------------------------------
    "Keyboard shortcuts":
        "Klavye kısayolları",
    "Go to a section":
        "Bir bölüme git",
    "Add a transaction":
        "İşlem ekle",
    "Search":
        "Ara",
    "Save the open form":
        "Açık formu kaydet",
    "Close a form without saving":
        "Formu kaydetmeden kapat",
    "Show this list":
        "Bu listeyi göster",

    # -- password fields ---------------------------------------------------
    "Hide password":
        "Şifreyi gizle",
    "Show password":
        "Şifreyi göster",
    "Hide":
        "Gizle",
    "Caps Lock is on":
        "Caps Lock açık",

    # -- backups and recovery ----------------------------------------------
    "Use a recovery key":
        "Kurtarma anahtarı kullan",
    "Choose your recovery key":
        "Kurtarma anahtarınızı seçin",
    "Helyosfer recovery key":
        "Helyosfer kurtarma anahtarı",
    "Use this recovery key?":
        "Bu kurtarma anahtarı kullanılsın mı?",
    "Its password is the one chosen when it was saved.":
        "Şifresi, anahtar kaydedilirken seçilen şifredir.",
    "Use it":
        "Kullan",
    "Scheduled backups":
        "Zamanlanmış yedekler",
    "Off. Turn on to have a backup taken by itself, into a folder you choose, keeping the newest ones.":
        "Kapalı. Açarsanız yedek, seçtiğiniz klasöre kendiliğinden alınır ve en yenileri saklanır.",
    "%1, into %2, keeping the newest %3. Last one: %4.":
        "%1, %2 klasörüne; en yeni %3 yedek saklanır. Sonuncusu: %4.",
    "Back up now":
        "Şimdi yedekle",
    "Set up":
        "Kur",
    "Recovery key":
        "Kurtarma anahtarı",
    "A small file that opens your records if Windows is reinstalled or you move to a new computer without a backup. Keep it away from this computer.":
        "Windows yeniden kurulursa ya da yedeksiz yeni bir bilgisayara geçerseniz kayıtlarınızı açan küçük bir dosya. Bu bilgisayardan ayrı bir yerde saklayın.",
    "Save recovery key":
        "Kurtarma anahtarını kaydet",
    "Copies kept by Helyosfer":
        "Helyosfer'in tuttuğu kopyalar",
    "None yet. Helyosfer keeps a copy before a restore, before an update and on each scheduled backup.":
        "Henüz yok. Helyosfer geri yüklemeden ve güncellemeden önce, ayrıca her zamanlanmış yedekte bir kopya tutar.",
    "Made by Helyosfer before a restore, before an update, and on schedule. Newest first.":
        "Helyosfer'in geri yüklemeden ve güncellemeden önce ve zamanlanmış olarak aldığı kopyalar. En yenisi üstte.",
    "Choose how often, where, and a backup password. The password is kept on this device so later backups need no typing; write it down, as restoring on another computer needs it.":
        "Ne sıklıkla, nereye alınacağını ve bir yedek şifresi seçin. Sonraki yedekler için tekrar yazmanız gerekmesin diye şifre bu cihazda saklanır; başka bir bilgisayarda geri yüklemek için gerekeceğinden bir yere not edin.",
    "How often":
        "Sıklık",
    "Keep the newest":
        "Saklanacak yedek sayısı",
    "Choose folder":
        "Klasör seç",
    "Choose a password for the recovery key file. Without both, it cannot be used; keep them apart from this computer.":
        "Kurtarma anahtarı dosyası için bir şifre seçin. İkisi bir arada olmadan kullanılamaz; ikisini de bu bilgisayardan ayrı saklayın.",
    "Password (at least 12 characters)":
        "Şifre (en az 12 karakter)",
    "Go back to this copy?":
        "Bu kopyaya dönülsün mü?",
    "The records are replaced with the copy taken before the update; the current ones are kept as another copy. Helyosfer then closes so it can start again.":
        "Kayıtlar güncellemeden önce alınan kopyayla değiştirilir; mevcut kayıtlar ayrı bir kopya olarak saklanır. Ardından Helyosfer yeniden başlayabilmek için kapanır.",
    "Recovery key accepted":
        "Kurtarma anahtarı kabul edildi",
    "This device can open your records again.":
        "Bu cihaz kayıtlarınızı yeniden açabiliyor.",
    "This recovery key could not be used. Check its password and that it belongs to these records.":
        "Bu kurtarma anahtarı kullanılamadı. Şifresini ve bu kayıtlara ait olduğunu kontrol edin.",
    "Scheduled backup":
        "Zamanlanmış yedek",
    "Before a restore":
        "Geri yüklemeden önce",
    "Before an update":
        "Güncellemeden önce",
    "Scheduled backups are on. The first one is in {0}. Keep the backup password safe: it is needed to restore on another computer.":
        "Zamanlanmış yedekler açık. İlki {0} klasöründe. Yedek şifresini güvende tutun: başka bir bilgisayarda geri yüklemek için gerekir.",
    "Scheduled backups are off. The backups already made are kept.":
        "Zamanlanmış yedekler kapalı. Alınmış yedekler duruyor.",
    "Backup saved to {0}.":
        "Yedek {0} olarak kaydedildi.",
    "Choose how often to back up.":
        "Ne sıklıkla yedekleneceğini seçin.",
    "Turn on scheduled backups first.":
        "Önce zamanlanmış yedekleri açın.",
    "Recovery key saved to {0}. With it and its password your records can be opened even if Windows is reinstalled.":
        "Kurtarma anahtarı {0} olarak kaydedildi. Bu dosya ve şifresiyle, Windows yeniden kurulsa bile kayıtlarınız açılabilir.",

    # -- date picker -------------------------------------------------------
    "Choose a date":
        "Tarih seç",
    "Yesterday":
        "Dün",

    # -- category rules ----------------------------------------------------
    "Change color":
        "Rengi değiştir",
    "Rules: a word in a quick-add line or a bank statement row puts it in a category. Yours are tried before Helyosfer's own guesses.":
        "Kurallar: hızlı eklemedeki ya da banka ekstresindeki bir kelime, kaydı bir kategoriye koyar. Sizin kurallarınız Helyosfer'in kendi tahminlerinden önce denenir.",
    "When the text has":
        "Metinde bu geçerse",
    "File it under":
        "Şu kategoriye koy",
    "Add rule":
        "Kural ekle",

    # -- transaction list --------------------------------------------------
    "All transactions":
        "Tüm işlemler",
    "Transaction deleted":
        "İşlem silindi",
    "Undo":
        "Geri al",
    "From":
        "Başlangıç",
    "To":
        "Bitiş",
    "All accounts":
        "Tüm hesaplar",
    "All categories":
        "Tüm kategoriler",
    "Contains":
        "İçeren",
    "Min ₺":
        "En az ₺",
    "Max ₺":
        "En çok ₺",
    "Export these to CSV":
        "Bunları CSV'ye aktar",
    "No transactions match these filters.":
        "Bu filtrelere uyan işlem yok.",
    "All":
        "Tümü",
    "{0} transactions":
        "{0} işlem",
    " (the newest {0} are shown)":
        " (en yeni {0} tanesi gösteriliyor)",
    "in {0} ₺":
        "giren {0} ₺",
    "out {0} ₺":
        "çıkan {0} ₺",
    "The transactions could not be loaded.":
        "İşlemler yüklenemedi.",

    # -- csv preview -------------------------------------------------------
    "Each row is added as a transaction with its original date and changes the account's balance. Check the rows below before importing.":
        "Her satır kendi tarihiyle bir işlem olarak eklenir ve hesabın bakiyesini değiştirir. İçe aktarmadan önce aşağıdaki satırları kontrol edin.",
    "Date column":
        "Tarih sütunu",
    "Amount column":
        "Tutar sütunu",
    "Description column":
        "Açıklama sütunu",
    "Purchases are listed as positive amounts (a card statement)":
        "Harcamalar pozitif tutar olarak listelenmiş (kart ekstresi)",
    "already in the account":
        "hesapta zaten var",
    "Column {0}":
        "{0}. sütun",
    "{0} rows will be added, {1} are already in the account, {2} could not be read. Net effect: {3} ₺.":
        "{0} satır eklenecek, {1} satır hesapta zaten var, {2} satır okunamadı. Net etki: {3} ₺.",

    # -- card statements and reminders -------------------------------------
    "Due day":
        "Son ödeme günü",
    "Payment due day for %1":
        "%1 için son ödeme günü",
    "The day of the month the statement must be paid by. Leave empty for ten days after the statement.":
        "Ekstrenin ödenmesi gereken ay günü. Boş bırakırsanız ekstreden on gün sonrası alınır.",
    "Day (1–31)":
        "Gün (1–31)",
    "Hide for now":
        "Şimdilik gizle",
    "Statement {0} ₺":
        "Ekstre {0} ₺",
    "due {0}":
        "son ödeme {0}",
    "minimum {0} ₺":
        "asgari {0} ₺",
    "{0} ₺ left to pay":
        "ödenecek {0} ₺",
    "paid":
        "ödendi",
    "Enter the day as a number from 1 to 31.":
        "Günü 1 ile 31 arasında bir sayı olarak girin.",
    "{0}: card statement due {1}, {2} left to pay (minimum {3} ₺)":
        "{0}: kart ekstresinin son ödemesi {1}, ödenecek {2} (asgari {3} ₺)",
    "{0}: {1} to pay by hand, {2}":
        "{0}: elle ödenecek {1}, {2}",
    "{0}: the target date has passed":
        "{0}: hedef tarih geçti",
    "{0} is behind; {1} more would put it on track":
        "{0} geride kaldı; {1} daha eklenirse yoluna girer",

    # -- investments -------------------------------------------------------
    "Commission (₺, optional)":
        "Komisyon (₺, isteğe bağlı)",
    "One row per symbol":
        "Her sembol tek satırda",
    "1 purchase":
        "1 alım",
    "%1 purchases":
        "%1 alım",
    "avg %1":
        "ort. %1",
    "Alert":
        "Alarm",
    "Target price for %1":
        "%1 için hedef fiyat",
    "Target prices for %1":
        "%1 için hedef fiyatlar",
    "Helyosfer tells you, on this screen and among the reminders, when the price goes above the upper target or below the lower one. Leave both empty to remove.":
        "Fiyat üst hedefin üstüne çıktığında ya da alt sınırın altına indiğinde Helyosfer bu ekranda ve hatırlatıcılarda haber verir. Kaldırmak için ikisini de boş bırakın.",
    "Above (₺)":
        "Üstünde (₺)",
    "Below (₺)":
        "Altında (₺)",
    "Yearly inflation (%)":
        "Yıllık enflasyon (%)",
    "For the real return of your assets: what they would have to be worth just to keep up with prices. Use the latest TÜFE figure, or leave empty to turn it off.":
        "Varlıklarınızın reel getirisi için: fiyatlara yetişebilmek için ne kadar etmeleri gerektiği. Son TÜFE oranını girin ya da kapatmak için boş bırakın.",
    "Prices as of {0}":
        "Fiyatlar {0} itibarıyla",
    "In dollars: {0} $ cost, {1} $ now ({2})":
        "Dolar bazında: maliyet {0} $, şimdi {1} $ ({2})",
    "After {0} % yearly inflation: {1}":
        "Yıllık %{0} enflasyondan sonra: {1}",
    "upper target":
        "üst hedef",
    "lower target":
        "alt sınır",
    "last known prices":
        "bilinen son fiyatlar",
    "{0} is at {1} ₺, above your target of {2} ₺":
        "{0} şu an {1} ₺; {2} ₺ olan hedefinizin üstünde",
    "{0} is at {1} ₺, below your limit of {2} ₺":
        "{0} şu an {1} ₺; {2} ₺ olan sınırınızın altında",
    "commission":
        "komisyon",
    "{0} reached your target price: {1} ₺":
        "{0} hedef fiyatınıza ulaştı: {1} ₺",
    "Enter the yearly inflation as a percentage, for example 32,9.":
        "Yıllık enflasyonu yüzde olarak girin; örneğin 32,9.",

    # -- getting started ---------------------------------------------------
    "Getting started":
        "Başlarken",
    "Got it":
        "Anladım",
    "Add your cards and accounts, with a card's statement day.":
        "Kartlarınızı ve hesaplarınızı ekleyin; kartlar için hesap kesim gününü de girin.",
    "Add what repeats: rent, bills, salary. Automatic ones record themselves.":
        "Tekrarlayanları ekleyin: kira, faturalar, maaş. Otomatik olanlar kendiliğinden işlenir.",
    "Bring in past months from your bank's statement (Settings, Import).":
        "Geçmiş ayları bankanızın ekstresinden alın (Ayarlar, İçe aktar).",
    "Plan the month's budget and set your pay day.":
        "Ayın bütçesini planlayın ve maaş gününüzü ayarlayın.",
    "Turn on scheduled backups and save a recovery key.":
        "Zamanlanmış yedekleri açın ve bir kurtarma anahtarı kaydedin.",
    "Type “250 market” above to add spending in one line. F1 lists the shortcuts.":
        "Tek satırda harcama eklemek için yukarıya “250 market” yazın. F1 kısayolları listeler.",
    "In insights":
        "İçgörülerde",
    " The balance earns {0} a year.":
        " Bakiye yılda {0} getiri sağlar.",

    # -- password seal -----------------------------------------------------
    "Encrypt with my password":
        "Şifremle de şifrele",
    "On. The records open only with your password on this device. If you forget it, only a backup or a recovery key brings them back.":
        "Açık. Kayıtlar bu cihazda yalnızca şifrenizle açılır. Şifrenizi unutursanız onları ancak bir yedek ya da kurtarma anahtarı geri getirir.",
    "Off. The password locks the window; Windows protects the key. Turn on so that the records cannot be opened without your password, even by someone signed in to your Windows account.":
        "Kapalı. Şifre pencereyi kilitler, anahtarı Windows korur. Açarsanız kayıtlar, Windows hesabınıza giriş yapmış biri tarafından bile şifreniz olmadan açılamaz.",
    "Encrypt your records with your password?":
        "Kayıtlarınız şifrenizle de şifrelensin mi?",
    "Stop encrypting with your password?":
        "Şifreyle şifreleme kapatılsın mı?",
    "From now on the records can only be opened with your password. If you forget it, there is no way back except a backup or a recovery key; save one first.":
        "Bundan sonra kayıtlar yalnızca şifrenizle açılabilir. Şifrenizi unutursanız bir yedek ya da kurtarma anahtarı dışında geri dönüş yolu yoktur; önce birini kaydedin.",
    "The records will again open on this Windows account without your password.":
        "Kayıtlar bu Windows hesabında yeniden şifreniz olmadan açılır.",
    "Your password":
        "Şifreniz",

    # -- notifications -----------------------------------------------------
    "Notifications":
        "Bildirimler",
    "Notify me":
        "Bana bildir",
    "Money coming in, automatic payments, large spending and budget limits appear behind the bell, and as Windows notifications.":
        "Gelen para, otomatik ödemeler, büyük harcamalar ve bütçe sınırları zilin altında ve Windows bildirimi olarak görünür.",
    "Money coming in":
        "Gelen para",
    "Salary and every other income.":
        "Maaş ve diğer bütün gelirler.",
    "Automatic payments":
        "Otomatik ödemeler",
    "Recurring payments and installments taken by themselves.":
        "Kendiliğinden alınan düzenli ödemeler ve taksitler.",
    "Budget limits":
        "Bütçe sınırları",
    "When a category reaches its warning level, and when it passes its plan.":
        "Bir kategori uyarı seviyesine geldiğinde ve planını aştığında.",
    "Windows notifications":
        "Windows bildirimleri",
    "Also show them in the corner of the screen, even while Helyosfer is in the background.":
        "Helyosfer arka plandayken bile ekranın köşesinde de göster.",
    "Show amounts":
        "Tutarları göster",
    "Turn off so that a notification on the screen does not show figures.":
        "Ekrandaki bildirimde rakam görünmesin diye kapatın.",
    "Large spending":
        "Büyük harcama",
    "A notification for any single spending of at least this much.":
        "Tek seferde en az bu kadarlık her harcama için bildirim.",
    "Summary":
        "Özet",
    "What came in and went out: each evening for the day, or each Monday for the week before.":
        "Gelen ve giden: her akşam o gün için ya da her pazartesi geçen hafta için.",
    "Keep running in the tray":
        "Bildirim alanında çalışmaya devam et",
    "Closing the window leaves Helyosfer in the notification area, so notifications still arrive. Quit from its tray menu.":
        "Pencereyi kapatınca Helyosfer bildirim alanında kalır ve bildirimler gelmeye devam eder. Tamamen çıkmak için simgenin menüsünü kullanın.",
    "Start with Windows":
        "Windows ile başlat",
    "Helyosfer starts in the tray when you sign in to Windows.":
        "Windows'a giriş yaptığınızda Helyosfer bildirim alanında başlar.",
    "Mark all read":
        "Tümünü okundu say",
    "Clear":
        "Temizle",
    "Nothing yet. Money coming in, automatic payments and budget limits will show here.":
        "Henüz bir şey yok. Gelen para, otomatik ödemeler ve bütçe sınırları burada görünecek.",
    "{0} new transactions":
        "{0} yeni işlem",
    "just now":
        "az önce",
    "{0} min ago":
        "{0} dk önce",
    "Money came in":
        "Para geldi",
    "Automatic payment taken":
        "Otomatik ödeme alındı",
    "New transactions":
        "Yeni işlemler",
    "Over budget: {0}":
        "Bütçe aşıldı: {0}",
    "{0} has used {1} % of its budget":
        "{0} bütçesinin %{1} kadarı kullanıldı",
    "{0} spent of {1}":
        "{1} planın {0} kadarı harcandı",
    "Payment to make":
        "Yapılacak ödeme",
    "Last week":
        "Geçen hafta",
    "out {0}":
        "çıkan {0}",
    "Card statement due":
        "Kart ekstresi ödenecek",
    "Savings goal behind":
        "Birikim hedefi geride",
    "Target price reached":
        "Hedef fiyata ulaşıldı",
    "{0}: due {1}":
        "{0}: son gün {1}",
    "net {0}":
        "net {0}",
    "Quit":
        "Çık",
    "in {0}":
        "giren {0}",
    "{0} left to pay":
        "ödenecek {0}",
    "Every evening":
        "Her akşam",
    "Every Monday":
        "Her pazartesi",
    "Enter the amount as a number, for example 5.000.":
        "Tutarı sayı olarak girin; örneğin 5.000.",

    # -- celebrations ------------------------------------------------------
    "Debt paid off":
        "Borç kapandı",
    "Goal reached":
        "Hedefe ulaşıldı",
    "Every installment is paid. Well done.":
        "Bütün taksitler ödendi. Tebrikler.",
    "The whole amount is saved. Well done.":
        "Tutarın tamamı biriktirildi. Tebrikler.",
}
