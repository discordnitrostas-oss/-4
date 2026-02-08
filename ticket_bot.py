import discord
from discord.ext import commands
from discord.ui import View, Button, Select, Modal, TextInput
from datetime import datetime

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ===== НАСТРОЙКИ =====
TOKEN = "MTQ2NjE5ODIwNjc1NjE2MzU5OA.GCtCN4.DI32ziKUZAZINs3rEU1LcgcWe0ig3BAIgkaszM"
SUPPORT_ROLE_ID = 1463893830305710304
TICKET_CATEGORY_ID = 1463893894944260286
LOG_CHANNEL_ID = 1463893983053746351
# =====================


def embed(title, desc, color=discord.Color.blurple()):
    return discord.Embed(
        title=title,
        description=desc,
        color=color,
        timestamp=datetime.utcnow()
    )


# ===== ОЦЕНКА САППОРТА =====
class RatingView(View):
    def __init__(self, support: discord.Member, user: discord.Member):
        super().__init__(timeout=300)
        self.support = support
        self.user = user

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user.id:
            await interaction.response.send_message(
                "❌ Вы не можете оценивать этот тикет.",
                ephemeral=True
            )
            return False
        return True

    async def send_rating(self, interaction, stars):
        log_channel = interaction.client.get_channel(LOG_CHANNEL_ID)

        await log_channel.send(
            embed=embed(
                "⭐ Оценка саппорта",
                f"Пользователь: {self.user.mention}\n"
                f"Саппорт: {self.support.mention}\n"
                f"Оценка: {'⭐' * stars} ({stars}/5)",
                discord.Color.gold()
            )
        )

        await interaction.response.edit_message(
            content="✅ Спасибо за вашу оценку!",
            view=None
        )

    @discord.ui.button(label="⭐", style=discord.ButtonStyle.secondary)
    async def one(self, i, b): await self.send_rating(i, 1)

    @discord.ui.button(label="⭐⭐", style=discord.ButtonStyle.secondary)
    async def two(self, i, b): await self.send_rating(i, 2)

    @discord.ui.button(label="⭐⭐⭐", style=discord.ButtonStyle.secondary)
    async def three(self, i, b): await self.send_rating(i, 3)

    @discord.ui.button(label="⭐⭐⭐⭐", style=discord.ButtonStyle.secondary)
    async def four(self, i, b): await self.send_rating(i, 4)

    @discord.ui.button(label="⭐⭐⭐⭐⭐", style=discord.ButtonStyle.success)
    async def five(self, i, b): await self.send_rating(i, 5)


# ===== MODAL ЗАКРЫТИЯ =====
class CloseReasonModal(Modal, title="Закрытие тикета"):
    reason = TextInput(label="Причина закрытия", required=True, max_length=300)

    def __init__(self, support, user):
        super().__init__()
        self.support = support
        self.user = user

    async def on_submit(self, interaction: discord.Interaction):
        log_channel = interaction.guild.get_channel(LOG_CHANNEL_ID)

        await log_channel.send(
            embed=embed(
                "🟨 Тикет закрыт",
                f"Канал: `{interaction.channel.name}`\n"
                f"Саппорт: {self.support.mention}\n"
                f"Причина: **{self.reason.value}**",
                discord.Color.orange()
            )
        )

        try:
            await self.user.send(
                embed=embed(
                    "⭐ Оцените работу саппорта",
                    f"С вами работал: {self.support.mention}\n\n"
                    "Пожалуйста, поставьте оценку:",
                    discord.Color.gold()
                ),
                view=RatingView(self.support, self.user)
            )
        except:
            pass

        await interaction.channel.delete()


# ===== VIEW ТИКЕТА =====
class TicketControlView(View):
    def __init__(self, owner):
        super().__init__(timeout=None)
        self.owner = owner
        self.support = None

    @discord.ui.button(label="🟦 Взять тикет", style=discord.ButtonStyle.primary)
    async def claim(self, interaction: discord.Interaction, button: Button):
        support_role = interaction.guild.get_role(SUPPORT_ROLE_ID)

        if support_role not in interaction.user.roles:
            await interaction.response.send_message("❌ Только саппорт.", ephemeral=True)
            return

        if self.support:
            await interaction.response.send_message("❌ Тикет уже взят.", ephemeral=True)
            return

        self.support = interaction.user
        button.disabled = True

        await interaction.channel.send(
            embed=embed(
                "🟦 Тикет взят в работу",
                f"Ответственный: {interaction.user.mention}",
                discord.Color.blue()
            )
        )

        await interaction.response.edit_message(view=self)

    @discord.ui.button(label="🔒 Закрыть тикет", style=discord.ButtonStyle.danger)
    async def close(self, interaction: discord.Interaction, button: Button):
        if interaction.user != self.support and not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Нет прав.", ephemeral=True)
            return

        await interaction.response.send_modal(
            CloseReasonModal(self.support, self.owner)
        )


# ===== СОЗДАНИЕ ТИКЕТА =====
class TicketTypeSelect(Select):
    def __init__(self):
        super().__init__(
            placeholder="Выберите тип тикета",
            options=[
                discord.SelectOption(label="Жалоба", emoji="⚠️"),
                discord.SelectOption(label="Покупка", emoji="💰"),
                discord.SelectOption(label="Вопрос", emoji="❓")
            ]
        )

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        category = guild.get_channel(TICKET_CATEGORY_ID)
        support_role = guild.get_role(SUPPORT_ROLE_ID)

        channel = await guild.create_text_channel(
            f"{self.values[0].lower()}-{interaction.user.name}",
            category=category,
            overwrites={
                guild.default_role: discord.PermissionOverwrite(view_channel=False),
                interaction.user: discord.PermissionOverwrite(view_channel=True),
                support_role: discord.PermissionOverwrite(view_channel=True)
            }
        )

        await channel.send(
            content=f"{interaction.user.mention} {support_role.mention}",
            embed=embed("🎫 Новый тикет", "Опишите вашу проблему 👇"),
            view=TicketControlView(interaction.user)
        )

        await interaction.response.send_message(
            f"✅ Тикет создан: {channel.mention}",
            ephemeral=True
        )


class TicketView(View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketTypeSelect())


@bot.command()
@commands.has_permissions(administrator=True)
async def ticket(ctx):
    await ctx.send(
        embed=embed("🎟 Система тикетов", "Выберите тип обращения."),
        view=TicketView()
    )


@bot.event
async def on_ready():
    print(f"✅ Бот запущен: {bot.user}")


bot.run(TOKEN)

