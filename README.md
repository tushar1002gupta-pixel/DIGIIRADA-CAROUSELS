# Digiirada Carousel Bot (GitHub Actions -> Telegram)

Makes Instagram carousels for **@digiirada** and sends them to **your Telegram** through your own bot. You download the slides + caption from Telegram and post on Instagram.

Three workflows (Actions tab, each with its own "Run workflow" button):
1. **1 - Digiirada Learning Course (0 to end)**: next lesson of the 121-lesson course in `curriculum.json` (foundations, ChatGPT/Claude/prompting, website, SEO on-page/off-page/technical, AEO/GEO, content, social, Google Ads budgeting & bidding, Meta Ads, e-commerce and its types, email/WhatsApp, analytics, influencer/affiliate, campaign planning, career).
2. **2 - Digiirada Daily Marketing Updates**: Gemini + Google Search finds real updates of the last 3 days (Google, Meta, Amazon, AI tools, SEO, India + international) and builds a carousel. Fewer than 3 real updates = nothing is sent. Type a **topic** (e.g. `Google March core update`, `Google spam update`) to get a special breaking-update carousel on exactly that, searched from official sources; if it cannot be confirmed, nothing is sent.
3. **3 - Extend the course**: type a module name and a count, Gemini adds new lessons to `curriculum.json` (no repeats). 121 lessons is about 4 months of daily posts; run this a few times to go to 6 months or more.

## Hooks, hashtags, strategy
`hooks.json` holds 11 hook formulas, carousel rules (optimise for saves and shares) and the hashtag rule: 3-5 relevant tags per post (1-2 broad, 2 niche, 1 branded `digiirada`), rotated daily, with keywords also in caption and slides. Edit it any time; the AI follows it.

## Setup (once)
1. **Telegram bot:** open @BotFather > /newbot > copy the token. Send any message to your new bot, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat` > `id`.
2. **Gemini key (free):** aistudio.google.com > Get API key.
3. **GitHub repo** (private is fine): push this folder. Settings > Secrets and variables > Actions > add secrets `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
4. **Test:** Actions > workflow 1 > Run workflow > tick "sample" (no Gemini needed). Slides arrive on Telegram.
5. **Real run:** run workflow 1 again without "sample", then workflow 2.
6. **Optional daily auto-run:** add repo variable `AUTO_RUN` = `true` (course 9:00 IST, updates 6:00 PM IST). Without it, workflows only run when you press the button.

## Everyday use
- Course progress is saved in `state.json` (next lesson number). Only moves forward after a successful Telegram send. To redo a lesson use the `lesson` box when running workflow 1.
- Edit lessons in `curriculum.json`; hooks, hashtag strategy and carousel rules in `hooks.json` (the AI follows them); colours/handle in `config.json`; logo files in `assets/`.
- Set `SEND_ORIGINALS=false` env in the workflow if you do not want the full-quality file copies.
- Preview locally: `pip install -r requirements.txt && python -m bot.run build --track course --sample`.

## Notes
- Text is Roman script (English + Hinglish). Devanagari needs an extra font.
- Skim AI lessons before posting for the first few days. The prompts forbid made-up stats and policies, but a quick check is cheap.
- If Google retires the model, change `gemini_model` in `config.json`.
