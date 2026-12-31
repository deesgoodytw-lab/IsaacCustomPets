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
        public string OverlayKey = "";
        public int ChosenFrame = 0;
        private bool isAttacking = false;
        private int attackCooldown = 0;

        public override void SetStaticDefaults()
        {
            Main.npcFrameCount[Type] = 64;
        }

        public override void SetDefaults()
        {
            NPC.width = 34;
            NPC.height = 50;
            NPC.damage = 18;
            NPC.defense = 10;
            NPC.lifeMax = 500;
            NPC.HitSound = SoundID.NPCHit1;
            NPC.DeathSound = SoundID.NPCDeath1;
            NPC.value = 0f;
            NPC.knockBackResist = 0.5f;
        }

        public void Configure(string key, int frame, int mode, string overlay = "")
        {
            SpriteKey = key;
            OverlayKey = overlay;
            ChosenFrame = frame % 5;
            NPC.ai[0] = mode;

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
                NPC.damage = 28;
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
                NPC.damage = 55;
                NPC.noGravity = true;
                NPC.noTileCollide = true;
                NPC.aiStyle = 4;
                AIType = NPCID.EyeofCthulhu;
            }
        }
        public override void FindFrame(int frameHeight)
        {
            int viewBlock = 0;
            if (ChosenFrame == 1) viewBlock = 0;
            else if (ChosenFrame == 2) viewBlock = 1;
            else if (ChosenFrame == 3) viewBlock = 2;
            else if (ChosenFrame == 4) viewBlock = 3;
            else
            {
                if (isAttacking) viewBlock = 3;
                else viewBlock = Math.Abs(NPC.velocity.X) > 0.6f ? 0 : 1;
            }

            int subFrame = 0;
            if (NPC.ai[0] == 0)
            {
                NPC.frameCounter += 0.25;
                subFrame = 2 + ((int)NPC.frameCounter % 14);
            }
            else if (NPC.velocity.Y != 0f)
            {
                subFrame = 1;
            }
            else if (Math.Abs(NPC.velocity.X) > 0.2f)
            {
                NPC.frameCounter += Math.Abs(NPC.velocity.X) * 0.22;
                subFrame = 2 + ((int)NPC.frameCounter % 14);
            }

            NPC.frame.Y = (viewBlock * 16 + subFrame) * frameHeight;
        }

        public override void AI()
        {
            if (attackCooldown > 0) attackCooldown--;
            isAttacking = false;

            if (NPC.ai[0] == 2 || NPC.ai[0] == 3)
            {
                Player targetP = Main.player[Player.FindClosest(NPC.position, NPC.width, NPC.height)];
                float d = Vector2.Distance(NPC.Center, targetP.Center);
                if (d < 340f)
                {
                    isAttacking = true;
                    if (attackCooldown == 0 && Main.netMode != NetmodeID.MultiplayerClient)
                    {
                        attackCooldown = 65;
                        Vector2 vel = Vector2.Normalize(targetP.Center - NPC.Center) * 8f;
                        Projectile.NewProjectile(NPC.GetSource_FromAI(), NPC.Center, vel, ProjectileID.WaterBolt, 16, 1f, Main.myPlayer);
                    }
                }
            }
            else
            {
                for (int i = 0; i < Main.maxNPCs; i++)
                {
                    NPC enemy = Main.npc[i];
                    if (enemy.active && !enemy.friendly && enemy.damage > 0 && Vector2.Distance(NPC.Center, enemy.Center) < 320f)
                    {
                        isAttacking = true;
                        if (attackCooldown == 0 && Main.netMode != NetmodeID.MultiplayerClient)
                        {
                            attackCooldown = 50;
                            Vector2 vel = Vector2.Normalize(enemy.Center - NPC.Center) * 9f;
                            Projectile.NewProjectile(NPC.GetSource_FromAI(), NPC.Center, vel, ProjectileID.WaterStream, 14, 1f, Main.myPlayer);
                        }
                        break;
                    }
                }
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
                Lighting.AddLight(NPC.Center, 0.8f, 0.5f, 0.9f);
            }
            else
            {
                NPC.spriteDirection = NPC.velocity.X >= 0 ? 1 : -1;
            }
        }

        public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor)
        {
            if (string.IsNullOrEmpty(SpriteKey)) return false;
            string path = $"IsaacCustomPets/Content/Entities/{SpriteKey}";
            if (!ModContent.HasAsset(path)) return false;
            Texture2D tex = ModContent.Request<Texture2D>(path, AssetRequestMode.ImmediateLoad).Value;
            int frameHeight = tex.Height / 64;
            int currentFrame = Math.Clamp(NPC.frame.Y / Math.Max(1, frameHeight), 0, 63);
            Rectangle srcRect = new Rectangle(0, currentFrame * frameHeight, tex.Width, frameHeight);
            SpriteEffects fx = NPC.spriteDirection == -1 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
            Vector2 origin = new Vector2(tex.Width * 0.5f, frameHeight * 0.5f);
            spriteBatch.Draw(tex, NPC.Center - screenPos, srcRect, drawColor, 0f, origin, NPC.scale, fx, 0f);

            if (!string.IsNullOrEmpty(OverlayKey))
            {
                string ovPath = $"IsaacCustomPets/Content/Popups/{OverlayKey}";
                if (ModContent.HasAsset(ovPath))
                {
                    Texture2D ovTex = ModContent.Request<Texture2D>(ovPath, AssetRequestMode.ImmediateLoad).Value;
                    Vector2 ovOrigin = ovTex.Size() * 0.5f;
                    Vector2 offset = new Vector2(0f, -14f);
                    spriteBatch.Draw(ovTex, NPC.Center + offset - screenPos, null, drawColor, 0f, ovOrigin, NPC.scale * 0.95f, fx, 0f);
                }
            }
            return false;
        }
    }
}
