# Step-by-step setup (Hinglish)

Total time: about 20 minutes, only once. After that you only press "Run workflow".

## Step 1: Telegram bot (free)
1. Telegram mein @BotFather kholo, `/newbot` bhejo, naam aur username do.
2. Wo ek **token** dega (jaise 123456:ABC...). Copy karke rakho. Ye `TELEGRAM_BOT_TOKEN` hai.
3. Apne naye bot ko open karke **Start** dabao aur "hi" bhejo.
4. Browser mein kholo: `https://api.telegram.org/bot<TOKEN>/getUpdates` (TOKEN ki jagah apna token). Output mein `"chat":{"id":123456789` dikhega. Wo number `TELEGRAM_CHAT_ID` hai.

## Step 2: Gemini API key (free)
1. aistudio.google.com par Google account se login karo.
2. "Get API key" > "Create API key". Copy karo. Ye `GEMINI_API_KEY` hai.
3. Credit card ki zaroorat nahi. Course carousels free tier par chalte hain.

## Step 3: GitHub par upload
1. github.com par account banao/login karo > **New repository** > naam `digiirada-carousel-bot` > **Private** > Create.
2. Zip extract karo. Repo page par "uploading an existing file" dabao aur extract kiya hua poora folder ka content drag-drop karo (`.github` folder bhi, ye hidden ho sakta hai: "Show hidden files" on karo). Commit karo.
   Agar `.github/workflows` upload nahi hua to repo mein "Add file > Create new file" se naam `.github/workflows/1-learning-course.yml` likh ke content paste karo (har workflow ke liye).

## Step 4: Secrets daalo
Repo > **Settings** > **Secrets and variables** > **Actions** > **New repository secret**. Teen secrets banao:
- `GEMINI_API_KEY`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

Phir **Settings > Actions > General > Workflow permissions** mein "Read and write permissions" select karke Save karo (taki course ka progress save ho sake).

## Step 5: Test
1. Repo ke **Actions** tab par jao. Agar "Enable workflows" dikhe to dabao.
2. Left side mein **1 - Digiirada Learning Course** > **Run workflow** > "sample" tick karo > Run. 1-2 minute mein Telegram par slides aa jayenge.
3. Dobara Run karo bina "sample" ke. Ab Gemini asli Lesson 1 banayega.
4. **2 - Digiirada Daily Marketing Updates** > Run workflow bhi ek baar chala ke dekho.

## Roz ka kaam
Actions tab > jis workflow ka carousel chahiye > **Run workflow** > Run. Bas.
- Course workflow har baar **agla lesson** bhejta hai, seedhi line mein (SEO khatam hone ke baad hi agla topic). Kal run karoge to agla lesson. Aapko topic nahi dhoondhna.
- Updates workflow khud aaj ki khabrein dhoondh ke carousel banata hai. Google core/spam update jaisi khaas khabar ke liye "topic" box mein likho.
- Chahte ho ki roz apne aap chale bina button dabaye: repo variable `AUTO_RUN` = `true` (Settings > Secrets and variables > Actions > Variables).
- Sab lessons khatam hone se pehle workflow 3 chala ke naye lessons add kar lo.
