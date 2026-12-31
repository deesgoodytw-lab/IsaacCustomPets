using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using System;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace IsaacCustomPets
{
    public class IsaacCustomPets : Mod { }

    public class IsaacSpawnerTablet : ModItem
    {
        public override void SetDefaults()
        {
            Item.width = 32;
            Item.height = 32;
            Item.useTime = 15;
            Item.useAnimation = 15;
            Item.useStyle = ItemUseStyleID.HoldUp;
            Item.rare = ItemRarityID.Purple;
            Item.UseSound = SoundID.MenuOpen;
        }

        public override bool? UseItem(Player player)
        {
            if (player.whoAmI == Main.myPlayer)
                ModContent.GetInstance<SpawnerUISystem>().ToggleUI();
            return true;
        }

        public override void AddRecipes()
        {
            CreateRecipe().AddIngredient(ItemID.DirtBlock, 1).Register();
        }
    }

    public class DynamicIsaacNPC : ModNPC
    {
        public override string Texture => "IsaacCustomPets/Content/UI/IsaacSpawnerTablet";

        public string SpriteKey = "";
        public int ChosenFrame = 0;
        public int TotalFrames = 1;

        public override void SetDefaults()
        {
            NPC.width = 42;
            NPC.height = 48;
            NPC.damage = 20;
            NPC.defense = 10;
            NPC.lifeMax = 500;
            NPC.HitSound = SoundID.NPCHit1;
            NPC.DeathSound = SoundID.NPCDeath1;
            NPC.value = 0f;
            NPC.knockBackResist = 0.5f;
        }

        public void Configure(string key, int frame, int mode)
        {
            SpriteKey = key;
            ChosenFrame = frame;
            NPC.ai[0] = mode;

            int count = 1;
            while (count < 8 && ModContent.HasAsset($"IsaacCustomPets/Content/Entities/{key}_{count}"))
                count++;
            TotalFrames = count;

            if (mode == 0)
            {
                NPC.friendly = true;
                NPC.dontTakeDamage = true;
                NPC.noGravity = true;
                NPC.noTileCollide = true;
                NPC.aiStyle = -1;
            }
            else if (mode == 1)
            {
                NPC.friendly = true;
                NPC.townNPC = true;
                NPC.dontTakeDamage = false;
                NPC.lifeMax = 2000;
                NPC.life = 2000;
                NPC.aiStyle = 7;
                AIType = NPCID.Guide;
            }
            else if (mode == 2)
            {
                NPC.friendly = false;
                NPC.lifeMax = 600;
                NPC.life = 600;
                NPC.damage = 35;
                NPC.aiStyle = 3;
                AIType = NPCID.Zombie;
            }
            else if (mode == 3)
            {
                NPC.friendly = false;
                NPC.boss = true;
                NPC.scale = 1.6f;
                NPC.lifeMax = 15000;
                NPC.life = 15000;
                NPC.damage = 65;
                NPC.noGravity = true;
                NPC.noTileCollide = true;
                NPC.aiStyle = 4;
                AIType = NPCID.EyeofCthulhu;
            }
        }

        public override void AI()
        {
            // Smooth live frame animation + subtle movement lean
            NPC.frameCounter++;
            if (NPC.frameCounter >= 9)
            {
                NPC.frameCounter = 0;
                if (TotalFrames > 1)
                    ChosenFrame = (ChosenFrame + 1) % TotalFrames;
            }

            if (NPC.ai[0] == 0)
            {
                Player p = Main.player[Player.FindClosest(NPC.position, NPC.width, NPC.height)];
                int myIndex = 0;
                int totalPets = 0;
                Vector2 separation = Vector2.Zero;

                for (int i = 0; i < Main.maxNPCs; i++)
                {
                    NPC other = Main.npc[i];
                    if (other.active && other.type == NPC.type && other.ai[0] == 0)
                    {
                        if (i == NPC.whoAmI) myIndex = totalPets;
                        totalPets++;
                        if (i != NPC.whoAmI)
                        {
                            Vector2 away = NPC.Center - other.Center;
                            float dist = away.Length();
                            if (dist < 68f)
                            {
                                Vector2 pushDir = dist > 0.1f ? away / dist : new Vector2((NPC.whoAmI % 2 == 0 ? 1 : -1), -0.5f);
                                separation += pushDir * (68f - dist) * 0.42f;
                            }
                        }
                    }
                }

                float spreadX = (-58f - (myIndex * 42f)) * p.direction;
                float waveY = -42f + (float)Math.Sin(Main.GameUpdateCount * 0.08f + myIndex * 1.4f) * 11f;
                Vector2 target = p.Center + new Vector2(spreadX, waveY);
                Vector2 diff = target - NPC.Center;
                if (diff.Length() > 1400f) NPC.Center = target;

                NPC.velocity = Vector2.Lerp(NPC.velocity, diff * 0.09f + separation, 0.2f);
                NPC.spriteDirection = (p.Center.X - NPC.Center.X) >= 0 ? 1 : -1;
                NPC.rotation = MathHelper.Clamp(NPC.velocity.X * 0.03f, -0.25f, 0.25f);
                Lighting.AddLight(NPC.Center, 0.8f, 0.5f, 0.9f);
            }
            else
            {
                NPC.spriteDirection = NPC.velocity.X >= 0 ? 1 : -1;
                NPC.rotation = MathHelper.Clamp(NPC.velocity.X * 0.02f, -0.18f, 0.18f);
            }
        }

        public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor)
        {
            if (string.IsNullOrEmpty(SpriteKey)) return false;
            string path = $"IsaacCustomPets/Content/Entities/{SpriteKey}_{ChosenFrame}";
            if (!ModContent.HasAsset(path)) path = $"IsaacCustomPets/Content/Entities/{SpriteKey}_0";
            Texture2D tex = ModContent.Request<Texture2D>(path, AssetRequestMode.ImmediateLoad).Value;
            SpriteEffects fx = NPC.spriteDirection == -1 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
            Vector2 origin = tex.Size() * 0.5f;
            spriteBatch.Draw(tex, NPC.Center - screenPos, null, drawColor, NPC.rotation, origin, NPC.scale, fx, 0f);
            return false;
        }
    }
}
