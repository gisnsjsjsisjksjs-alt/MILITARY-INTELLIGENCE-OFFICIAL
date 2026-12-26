import json
import os
from datetime import datetime, timezone
import discord
from discord import app_commands
from discord.ext import commands

MAIN_GUILD_ID = 1583494247942983753
MAIN_GUILD = discord.Object(id=MAIN_GUILD_ID)

ACK_GUILD_ID = int(os.getenv("ACK_GUILD_ID", "1566960135606112378"))
ACK_CHANNEL_ID = int(os.getenv("ACK_CHANNEL_ID", "1586142469287051455"))

ANNOUNCEMENTS_CHANNEL_ID = int(os.getenv("ANNOUNCEMENTS_CHANNEL_ID", "1583583741358383125"))
DRAFT_CHANNEL_ID = int(os.getenv("DRAFT_CHANNEL_ID", "1585824833969856532"))
INTEL_LOG_CHANNEL_ID = int(os.getenv("INTEL_LOG_CHANNEL_ID", "0"))
INTEL_ROLE_IDS = [1583565258578989157, 1583586303000182794]

CASES_FILE = os.getenv("CASES_FILE", "cases_db.json")

intents = discord.Intents.default()
intents.members = True  # تأكد إنه متفعل في Discord Developer Portal

bot = commands.Bot(command_prefix="!", intents=intents)


# ================= تخزين ملفات التحقيق =================
def load_cases() -> dict:
    if not os.path.exists(CASES_FILE):
        return {"counter": 0, "cases": {}}
    try:
        with open(CASES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict) and "cases" in data:
                data.setdefault("counter", len(data["cases"]))
                return data
    except Exception as e:
        print(f"Failed to load {CASES_FILE}: {e}")
    return {"counter": 0, "cases": {}}


def save_cases(data: dict) -> None:
    try:
        with open(CASES_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Failed to save {CASES_FILE}: {e}")


cases_store = load_cases()


def create_case_record(target_id: int, investigator_id: int, violation: str, summary: str) -> dict:
    cases_store["counter"] += 1
    year = datetime.now(timezone.utc).year
    case_id = f"INV-{year}-{cases_store['counter']:03d}"
    record = {
        "case_id": case_id,
        "target_id": target_id,
        "investigator_id": investigator_id,
        "violation": violation,
        "summary": summary,
        "status": "OPEN",
        "verdict": None,
        "verdict_notes": None,
        "opened_at": datetime.now(timezone.utc).isoformat(),
        "closed_at": None,
    }
    cases_store["cases"][case_id] = record
    save_cases(cases_store)
    return record


# ================= صلاحيات وفحوصات =================
def is_intel_staff(member: discord.abc.User) -> bool:
    if not isinstance(member, discord.Member):
        return False
    if member.guild_permissions.administrator:
        return True
    return any(r.id in INTEL_ROLE_IDS for r in member.roles)


async def ensure_draft_channel(interaction: discord.Interaction) -> bool:
    if interaction.channel_id != DRAFT_CHANNEL_ID:
        await interaction.response.send_message(
            f"هذا الأمر متاح فقط داخل روم الدرافت <#{DRAFT_CHANNEL_ID}>.",
            ephemeral=True,
        )
        return False
    return True


async def get_channel_safe(channel_id: int):
    if not channel_id:
        return None
    channel = bot.get_channel(channel_id)
    if channel is None:
        try:
            channel = await bot.fetch_channel(channel_id)
        except Exception as e:
            print(f"Failed to fetch channel {channel_id}: {e}")
            return None
    return channel


async def send_archive_embed(embed: discord.Embed, tag: str = "ARCHIVE") -> None:
    log_channel = await get_channel_safe(ACK_CHANNEL_ID)
    if isinstance(log_channel, discord.TextChannel):
        if ACK_GUILD_ID:
            existing_footer = embed.footer.text or ""
            sep = " • " if existing_footer else ""
            embed.set_footer(text=f"{existing_footer}{sep}Archive Guild: {ACK_GUILD_ID}")
        try:
            await log_channel.send(embed=embed)
            print(f"[{tag}] Sent to archive channel {ACK_CHANNEL_ID}")
        except Exception as e:
            print(f"[{tag}] Failed to send to {ACK_CHANNEL_ID}: {e}")


def build_mird_embed(title: str, body: str) -> discord.Embed:
    embed = discord.Embed(
        title=title.strip() or "MIRD // OFFICIAL DISPATCH",
        description=body.strip(),
        color=discord.Color.dark_red(),
    )
    embed.set_footer(text="MIRD Command • Official Dispatch")
    return embed


def build_next_steps_embed(source_title: str) -> discord.Embed:
    upper_title = source_title.upper()

    if "SUMMONS" in upper_title or "INV-" in upper_title:
        return discord.Embed(
            title="⚖️ MIRD // تعليمات المثول للتحقيق",
            description=(
                "تم إتلاف إشعار الاستدعاء وتسجيل تأكيدك.\n\n"
                "**المطلوب منك الآن:**\n"
                "1. التواجد في الموعد والروم المحددين قبل الوقت بـ 5 دقائق.\n"
                "2. الالتزام بالصمت التام وعدم مناقشة القضية مع أي عضو آخر.\n"
                "3. إحضار رقم القضية أو إفادتك المباشرة عند طلبها من المحقق."
            ),
            color=discord.Color.from_rgb(180, 90, 30),
        )

    if "CREDENTIAL" in upper_title or "COC" in upper_title:
        return discord.Embed(
            title="🛡️ MIRD // الخطوات التالية للتدريب",
            description=(
                "تم إتلاف الرسالة السابقة وتسجيل تأكيدك.\n\n"
                "**المطلوب منك الآن:**\n"
                "1. جهّز نفسك قبل الموعد المحدد بـ 10 دقائق.\n"
                "2. التزم بالصمت اللاسلكي ولا تذكر اسم الدورة في أي شات عام.\n"
                "3. انتظر استدعاء الضابط المسؤول أو تعليمات الدخول المباشرة."
            ),
            color=discord.Color.from_rgb(212, 175, 55),
        )

    return discord.Embed(
        title="🕶️ MIRD // الخطوات التالية بعد التأكيد",
        description=(
            "تم إتلاف دعوة الـ Handpick وتسجيل تعهدك بالسرية.\n\n"
            "**المطلوب منك الآن:**\n"
            "1. لا تفتح أي نقاش أو تلميح عن الاختيار في السيرفر العام.\n"
            "2. ابقَ متاحاً للرد على ضابط المخابرات عند بدء الفرز.\n"
            "3. أي محاولة تسريب أو تصوير ستُلغي ترشيحك فوراً."
        ),
        color=discord.Color.from_rgb(35, 165, 90),
    )


class IntelAckView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="أؤكد الاستلام والالتزام بالسرية",
        style=discord.ButtonStyle.secondary,
        custom_id="mird_dm_ack",
    )
    async def ack(self, interaction: discord.Interaction, button: discord.ui.Button):
        source_title = "MIRD Directive"
        if interaction.message and interaction.message.embeds:
            source_title = interaction.message.embeds[0].title or source_title

        try:
            if not interaction.response.is_done():
                await interaction.response.defer()
        except discord.NotFound:
            pass
        except Exception as e:
            print(f"ACK defer error: {e}")

        if interaction.message:
            try:
                await interaction.message.delete()
            except discord.NotFound:
                pass
            except Exception as e:
                print(f"ACK delete message error: {e}")

        try:
            await interaction.user.send(embed=build_next_steps_embed(source_title))
        except Exception as e:
            print(f"ACK next-steps DM error: {e}")

        log_embed = discord.Embed(
            title="✅ MIRD // DM ACKNOWLEDGED & PURGED",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow(),
        )
        log_embed.add_field(
            name="العضو",
            value=f"{interaction.user} (`{interaction.user.id}`)",
            inline=False,
        )
        log_embed.add_field(name="الرسالة", value=source_title, inline=False)
        await send_archive_embed(log_embed, tag="ACK")


# ================= أمر النشر القديم =================
@bot.tree.command(name="dispatch", description="إرسال توجيه رسمي من روم الدرافت إلى announcements")
@app_commands.describe(
    message="نص الإعلان المطلوب نشره",
    title="عنوان اختياري للإعلان (الافتراضي MIRD // OFFICIAL DISPATCH)",
)
async def dispatch(
    interaction: discord.Interaction,
    message: str,
    title: str = "MIRD // OFFICIAL DISPATCH",
):
    if not await ensure_draft_channel(interaction):
        return

    announcements = await get_channel_safe(ANNOUNCEMENTS_CHANNEL_ID)
    if announcements is None:
        await interaction.response.send_message(
            "تعذر الوصول إلى روم announcements. تأكد من الـ ID وصلاحيات البوت.",
            ephemeral=True,
        )
        return

    try:
        await announcements.send(embed=build_mird_embed(title, message))
        await interaction.response.send_message(
            f"تم إرسال الإعلان إلى <#{ANNOUNCEMENTS_CHANNEL_ID}>.",
            ephemeral=True,
        )
    except discord.Forbidden:
        await interaction.response.send_message(
            "البوت لا يملك صلاحية الإرسال في روم announcements.",
            ephemeral=True,
        )


# ================= 1. رسالة الاختيار السري (Handpick) =================
@bot.tree.command(name="intel_handpick", description="إرسال دعوة اختيار سري (Handpick) للانضمام للمخابرات")
@app_commands.describe(
    target="العضو المختار",
    note="ملاحظة إضافية أو تعليمات التقديم (اختياري)",
)
async def intel_handpick(
    interaction: discord.Interaction,
    target: discord.Member,
    note: str = "انتظر التواصل القادم من الضابط المسؤول ولا تبادر بالسؤال في القنوات العامة.",
):
    if not await ensure_draft_channel(interaction):
        return
    if not is_intel_staff(interaction.user):
        await interaction.response.send_message("هذا الأمر لقيادة المخابرات فقط.", ephemeral=True)
        return

    embed = discord.Embed(
        title="🔒 MIRD // CLASSIFIED HANDPICK INVITATION",
        description=(
            "━━━━━━━━━━━━━━━━━━━━\n"
            "**Classification:** `TOP SECRET • EYES ONLY`\n"
            f"**Recipient:** {target.mention}\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "تم رصد أدائك وتقييمك من قِبل قيادة **المخابرات والاستطلاع العسكري (MIRD)**، "
            "وقد تم اختيارك بشكل سري (**Handpicked**) كمرشح محتمل للانضمام إلى الجهاز.\n\n"
            f"**التعليمات الحالية:**\n> {note}\n\n"
            "⚠️ **تحذير أمني صارم:**\n"
            "يُحظر تماماً تصوير هذه الرسالة أو مشاركتها أو الإفصاح عن محتواها أو تلميح أي شخص بوجودها. "
            "**أي تسريب أو إفشاء سيؤدي فوراً إلى استبعادك نهائياً وتوقيع عقوبة انضباطية وأمنية شديدة بحقك.**"
        ),
        color=discord.Color.from_rgb(20, 20, 25),
    )
    embed.set_author(name="MILITARY INTELLIGENCE & RECONNAISSANCE DIRECTORATE")
    embed.set_footer(text="MIRD Internal Security • Unauthorized disclosure is strictly prohibited")

    try:
        await target.send(embed=embed, view=IntelAckView())
        log_ch = await get_channel_safe(INTEL_LOG_CHANNEL_ID)
        if isinstance(log_ch, discord.TextChannel):
            await log_ch.send(f"🕶️ **Handpick Sent** → {target.mention} by {interaction.user.mention}")
        await interaction.response.send_message(
            f"✅ تم إرسال دعوة الـ **Handpick** إلى {target.mention} في الخاص.",
            ephemeral=True,
        )
    except discord.Forbidden:
        await interaction.response.send_message(
            f"❌ فشل الإرسال: {target.mention} قافل الرسائل الخاصة (DMs).",
            ephemeral=True,
        )


# ================= 2. رسالة العقاب / خرق السرية =================
@bot.tree.command(name="intel_penalty", description="إرسال إشعار عقوبة رسمي بسبب كشف أو تسريب معلومات")
@app_commands.describe(
    target="العضو المخالف",
    violation="تفاصيل المخالفة (مثال: إفشاء دعوة Handpick)",
    penalty="العقوبة المقررة (مثال: استبعاد نهائي + بلاك ليست)",
)
async def intel_penalty(
    interaction: discord.Interaction,
    target: discord.Member,
    violation: str,
    penalty: str,
):
    if not await ensure_draft_channel(interaction):
        return
    if not is_intel_staff(interaction.user):
        await interaction.response.send_message("هذا الأمر لقيادة المخابرات فقط.", ephemeral=True)
        return

    embed = discord.Embed(
        title="🚨 MIRD // SECURITY BREACH & PENALTY NOTICE",
        description=(
            "━━━━━━━━━━━━━━━━━━━━\n"
            "**Status:** `DISCIPLINARY ACTION ISSUED`\n"
            f"**Subject:** {target.mention}\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"**المخالفة المرصودة:**\n> {violation}\n\n"
            f"**القرار والعقوبة:**\n> {penalty}\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "صدر هذا القرار من إدارة الأمن الداخلي بـ **MIRD** لمخالفة قواعد السرية والانضباط. "
            "يُعتبر هذا الإشعار نهائياً ومُسجلاً في ملفك."
        ),
        color=discord.Color.dark_red(),
    )
    embed.set_author(name="MIRD • INTERNAL SECURITY & DISCIPLINE")
    embed.set_footer(text="MIRD Command • Breach of Confidentiality Protocol")

    try:
        await target.send(embed=embed)
        log_ch = await get_channel_safe(INTEL_LOG_CHANNEL_ID)
        if isinstance(log_ch, discord.TextChannel):
            await log_ch.send(
                f"🚨 **Penalty Issued** → {target.mention} | Violation: `{violation}` | By: {interaction.user.mention}"
            )
        await interaction.response.send_message(
            f"✅ تم إرسال إشعار العقوبة إلى {target.mention} في الخاص.",
            ephemeral=True,
        )
    except discord.Forbidden:
        await interaction.response.send_message(
            f"❌ فشل الإرسال: {target.mention} قافل الرسائل الخاصة (DMs).",
            ephemeral=True,
        )


# ================= 3. رسالة تدريب Classified Operations Credential =================
@bot.tree.command(name="intel_credential", description="إرسال اعتماد أو تفاصيل تدريب Classified Operations Credential")
@app_commands.describe(
    target="العضو المتدرب",
    cred_code="رمز الاعتماد / الدورة (مثال: COC-04)",
    time_and_place="الوقت والمكان أو تفاصيل الدخول",
    instructions="تعليمات إضافية للتدريب (اختياري)",
)
async def intel_credential(
    interaction: discord.Interaction,
    target: discord.Member,
    cred_code: str,
    time_and_place: str,
    instructions: str = "الالتزام الكامل بالصمت اللاسلكي والسرية التامة. يمنع إبلاغ أي عضو خارج الدورة.",
):
    if not await ensure_draft_channel(interaction):
        return
    if not is_intel_staff(interaction.user):
        await interaction.response.send_message("هذا الأمر لقيادة المخابرات فقط.", ephemeral=True)
        return

    embed = discord.Embed(
        title=f"🛡️ MIRD // CLASSIFIED OPERATIONS CREDENTIAL [{cred_code.upper()}]",
        description=(
            "━━━━━━━━━━━━━━━━━━━━\n"
            "**Classification:** `CLASSIFIED • NEED TO KNOW`\n"
            f"**Trainee:** {target.mention}\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "تم ترشيحك وتفعيل بياناتك لحضور تدريب **Classified Operations Credential**.\n\n"
            f"**🕒 التوقيت والموقع / البيانات:**\n> {time_and_place}\n\n"
            f"**📋 التعليمات:**\n> {instructions}\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "⚠️ **تنبيه:** هذه البيانات خاصة بك وحدك ويُمنع تداولها أو تصويرها."
        ),
        color=discord.Color.from_rgb(212, 175, 55),
    )
    embed.set_author(name="MIRD • CLASSIFIED TRAINING DIVISION")
    embed.set_footer(text="Classified Operations Credential • Do Not Share")

    try:
        await target.send(embed=embed, view=IntelAckView())
        log_ch = await get_channel_safe(INTEL_LOG_CHANNEL_ID)
        if isinstance(log_ch, discord.TextChannel):
            await log_ch.send(
                f"🛡️ **COC Training Sent** (`{cred_code.upper()}`) → {target.mention} by {interaction.user.mention}"
            )
        await interaction.response.send_message(
            f"✅ تم إرسال تدريب **Classified Operations Credential** إلى {target.mention}.",
            ephemeral=True,
        )
    except discord.Forbidden:
        await interaction.response.send_message(
            f"❌ فشل الإرسال: {target.mention} قافل الرسائل الخاصة (DMs).",
            ephemeral=True,
        )


# ================= التحقيقات العسكرية (Investigations) =================
@bot.tree.command(name="mil_case_open", description="فتح ملف تحقيق عسكري جديد وتسجيله في الأرشيف")
@app_commands.describe(
    target="العضو محل الفحص أو التحقيق",
    violation="نوع المخالفة أو سبب فتح الملف",
    summary="ملخص مختصر للوقائع (اختياري)",
)
async def mil_case_open(
    interaction: discord.Interaction,
    target: discord.Member,
    violation: str,
    summary: str = "قيد الفحص المبدئي بواسطة لجنة الانضباط والمخابرات.",
):
    if not await ensure_draft_channel(interaction):
        return
    if not is_intel_staff(interaction.user):
        await interaction.response.send_message("هذا الأمر لقيادة المخابرات فقط.", ephemeral=True)
        return

    record = create_case_record(
        target_id=target.id,
        investigator_id=interaction.user.id,
        violation=violation.strip(),
        summary=summary.strip(),
    )
    case_id = record["case_id"]

    archive_embed = discord.Embed(
        title=f"📁 MIRD // CASE OPENED [{case_id}]",
        color=discord.Color.orange(),
        timestamp=discord.utils.utcnow(),
    )
    archive_embed.add_field(name="الطرف", value=f"{target} (`{target.id}`)", inline=False)
    archive_embed.add_field(name="المحقق", value=f"{interaction.user} (`{interaction.user.id}`)", inline=False)
    archive_embed.add_field(name="المخالفة", value=violation, inline=False)
    archive_embed.add_field(name="الملخص", value=summary, inline=False)
    archive_embed.set_footer(text=f"Case: {case_id} • Status: OPEN")
    await send_archive_embed(archive_embed, tag="CASE_OPEN")

    dm_status = "تم إخطار العضو في الخاص."
    try:
        dm_embed = discord.Embed(
            title=f"📁 MIRD // INVESTIGATION NOTICE [{case_id}]",
            description=(
                f"تم فتح ملف تحقيق رسمي برقم **`{case_id}`** يخصك.\n"
                f"**البند:** {violation}\n"
                "يُمنع مناقشة هذا الملف في أي قناة عامة لحين صدور الاستدعاء أو القرار."
            ),
            color=discord.Color.orange(),
        )
        await target.send(embed=dm_embed)
    except discord.Forbidden:
        dm_status = "تعذر إرسال إشعار الخاص (العضو قافل الـ DMs)."

    await interaction.response.send_message(
        f"✅ تم فتح الملف **`{case_id}`** للعضو {target.mention}. {dm_status}",
        ephemeral=True,
    )


@bot.tree.command(name="mil_summons", description="إرسال استدعاء رسمي للمثول أمام التحقيق")
@app_commands.describe(
    case_id="رقم القضية (مثال: INV-2026-001)",
    time_and_place="موعد الجلسة والروم أو المكان",
    notes="تعليمات إضافية للاستدعاء (اختياري)",
)
async def mil_summons(
    interaction: discord.Interaction,
    case_id: str,
    time_and_place: str,
    notes: str = "الالتزام بالحضور في الموعد المحدد وعدم اصطحاب أي أطراف خارجية.",
):
    if not await ensure_draft_channel(interaction):
        return
    if not is_intel_staff(interaction.user):
        await interaction.response.send_message("هذا الأمر لقيادة المخابرات فقط.", ephemeral=True)
        return

    code = case_id.strip().upper()
    record = cases_store["cases"].get(code)
    if not record:
        await interaction.response.send_message(f"❌ لم يتم العثور على ملف تحقيق بالرقم `{code}`.", ephemeral=True)
        return

    target_id = record["target_id"]
    target_user = interaction.guild.get_member(target_id) if interaction.guild else None
    if target_user is None:
        try:
            target_user = await bot.fetch_user(target_id)
        except Exception:
            target_user = None

    if target_user is None:
        await interaction.response.send_message("❌ تعذر الوصول إلى حساب العضو المطلوب.", ephemeral=True)
        return

    summons_embed = discord.Embed(
        title=f"⚖️ MIRD // SUMMONS FOR INQUIRY [{code}]",
        description=(
            "━━━━━━━━━━━━━━━━━━━━\n"
            "**Status:** `MANDATORY APPEARANCE`\n"
            f"**Case ID:** `{code}`\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "أنت مُستدعى رسمياً للمثول أمام لجنة التحقيق والانضباط.\n\n"
            f"**🕒 الموعد والمكان:**\n> {time_and_place}\n\n"
            f"**📋 تعليمات:**\n> {notes}"
        ),
        color=discord.Color.from_rgb(180, 90, 30),
    )
    summons_embed.set_footer(text=f"MIRD Internal Inquiry • {code}")

    try:
        await target_user.send(embed=summons_embed, view=IntelAckView())
    except discord.Forbidden:
        await interaction.response.send_message(
            f"❌ فشل إرسال الاستدعاء: {target_user.mention} قافل الرسائل الخاصة (DMs).",
            ephemeral=True,
        )
        return

    record["status"] = "SUMMONED"
    save_cases(cases_store)

    archive_embed = discord.Embed(
        title=f"⚖️ MIRD // SUMMONS ISSUED [{code}]",
        color=discord.Color.from_rgb(180, 90, 30),
        timestamp=discord.utils.utcnow(),
    )
    archive_embed.add_field(name="العضو", value=f"{target_user} (`{target_user.id}`)", inline=False)
    archive_embed.add_field(name="المصدر", value=f"{interaction.user} (`{interaction.user.id}`)", inline=False)
    archive_embed.add_field(name="الموعد والمكان", value=time_and_place, inline=False)
    archive_embed.set_footer(text=f"Case: {code} • Status: SUMMONED")
    await send_archive_embed(archive_embed, tag="SUMMONS")

    await interaction.response.send_message(
        f"✅ تم إرسال الاستدعاء للملف **`{code}`** إلى {target_user.mention}.",
        ephemeral=True,
    )


@bot.tree.command(name="mil_case_close", description="إغلاق ملف تحقيق وتسجيل القرار النهائي في الأرشيف")
@app_commands.describe(
    case_id="رقم القضية (مثال: INV-2026-001)",
    verdict="القرار النهائي",
    notes="حيثيات القرار أو ملاحظات الإغلاق",
)
@app_commands.choices(
    verdict=[
        app_commands.Choice(name="حفظ الملف", value="حفظ الملف"),
        app_commands.Choice(name="إنذار شفهي", value="إنذار شفهي"),
        app_commands.Choice(name="تحويل إلى عقوبة", value="تحويل إلى عقوبة"),
        app_commands.Choice(name="تبرئة ورفع الشبهة", value="تبرئة ورفع الشبهة"),
    ]
)
async def mil_case_close(
    interaction: discord.Interaction,
    case_id: str,
    verdict: app_commands.Choice[str],
    notes: str = "تم إغلاق الملف بعد استكمال الفحص.",
):
    if not await ensure_draft_channel(interaction):
        return
    if not is_intel_staff(interaction.user):
        await interaction.response.send_message("هذا الأمر لقيادة المخابرات فقط.", ephemeral=True)
        return

    code = case_id.strip().upper()
    record = cases_store["cases"].get(code)
    if not record:
        await interaction.response.send_message(f"❌ لم يتم العثور على ملف تحقيق بالرقم `{code}`.", ephemeral=True)
        return

    record["status"] = "CLOSED"
    record["verdict"] = verdict.value
    record["verdict_notes"] = notes.strip()
    record["closed_at"] = datetime.now(timezone.utc).isoformat()
    save_cases(cases_store)

    target_id = record["target_id"]
    target_user = interaction.guild.get_member(target_id) if interaction.guild else None
    if target_user is None:
        try:
            target_user = await bot.fetch_user(target_id)
        except Exception:
            target_user = None

    archive_embed = discord.Embed(
        title=f"🔒 MIRD // CASE CLOSED [{code}]",
        color=discord.Color.dark_grey(),
        timestamp=discord.utils.utcnow(),
    )
    archive_embed.add_field(name="الطرف", value=f"{target_user or 'Unknown'} (`{target_id}`)", inline=False)
    archive_embed.add_field(name="القرار", value=verdict.value, inline=False)
    archive_embed.add_field(name="الملاحظات", value=notes, inline=False)
    archive_embed.add_field(name="أُغلق بواسطة", value=f"{interaction.user} (`{interaction.user.id}`)", inline=False)
    archive_embed.set_footer(text=f"Case: {code} • Status: CLOSED")
    await send_archive_embed(archive_embed, tag="CASE_CLOSE")

    if target_user is not None:
        try:
            dm_embed = discord.Embed(
                title=f"📌 MIRD // CASE VERDICT [{code}]",
                description=(
                    f"تم إغلاق ملف التحقيق **`{code}`**.\n"
                    f"**القرار:** {verdict.value}\n"
                    f"**الملاحظات:** {notes}"
                ),
                color=discord.Color.dark_grey(),
            )
            await target_user.send(embed=dm_embed)
        except discord.Forbidden:
            pass

    await interaction.response.send_message(
        f"✅ تم إغلاق الملف **`{code}`** بقرار: **{verdict.value}**.",
        ephemeral=True,
    )


@bot.event
async def on_ready():
    bot.add_view(IntelAckView())
    bot.tree.copy_global_to(guild=MAIN_GUILD)
    await bot.tree.sync(guild=MAIN_GUILD)
    print(f"MIRD Bot online as {bot.user} | Synced to {MAIN_GUILD_ID}")


def main():
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise RuntimeError("DISCORD_TOKEN is missing in Railway Variables.")
    bot.run(token)


if __name__ == "__main__":
    main()
