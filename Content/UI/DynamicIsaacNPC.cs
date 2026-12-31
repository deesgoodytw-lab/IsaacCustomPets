using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using System;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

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

    // Custom projectile that renders the exact held item / Rainbow Poop texture instead of blue sparkles!
    public class IsaacRelicProjectile : ModProjectile
    {
        public override string Texture => "IsaacCustomPets/Content/UI/IsaacSpawnerTablet";
        public string EffectKey = "";

        public override void SetDefaults()
        {
            Projectile.width = 28;
            Projectile.height = 28;
            Projectile.friendly = true;
            Projectile.DamageType = DamageClass.Magic;
            Projectile.penetrate = 2;
            Projectile.timeLeft = 180;
            Projectile.tileCollide = true;
        }

        public override void AI()
        {
            Projectile.rotation += 0.18f * Projectile.direction;
        }

        public override bool PreDraw(ref Color lightColor)
        {
            string p = $"IsaacCustomPets/Content/Popups/{EffectKey}";
            if (!string.IsNullOrEmpty(EffectKey) && ModContent.HasAsset(p))
            {
                Texture2D tex = ModContent.Request<Texture2D>(p, AssetRequestMode.ImmediateLoad).Value;
                float fit = Math.Min(36f / Math.Max(1, tex.Width), 36f / Math.Max(1, tex.Height));
                Main.EntitySpriteDraw(tex, Projectile.Center - Main.screenPosition, null, lightColor, Projectile.rotation, tex.Size() * 0.5f, fit, SpriteEffects.None, 0);
                return false;
            }
            return true;
        }
    }

    public class IsaacRelicOrb : ModItem
    {
        public override string Texture => "IsaacCustomPets/Content/UI/IsaacSpawnerTablet";
        public string EffectKey = "";
        public string EffectLabel = "Isaac Relic";
        public bool IsPopup = false;

        public override void SetDefaults()
        {
            Item.width = 32;
            Item.height = 32;
            Item.useTime = 18;
            Item.useAnimation = 18;
            Item.useStyle = ItemUseStyleID.Shoot;
            Item.damage = 28;
            Item.DamageType = DamageClass.Magic;
            Item.knockBack = 3f;
            Item.rare = ItemRarityID.Pink;
            Item.UseSound = SoundID.Item21;
            Item.autoReuse = true;
            Item.shoot = ModContent.ProjectileType<IsaacRelicProjectile>();
            Item.shootSpeed = 11f;
        }

        public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback)
        {
            int idx = Projectile.NewProjectile(source, position, velocity, type, damage, knockback, player.whoAmI);
            if (idx >= 0 && idx < Main.maxProjectiles && Main.projectile[idx].ModProjectile is IsaacRelicProjectile proj)
                proj.EffectKey = EffectKey;
            return false;
        }

        public override bool? UseItem(Player player)
        {
            if (player.whoAmI == Main.myPlayer && !string.IsNullOrEmpty(EffectKey))
            {
                ModContent.GetInstance<SpawnerUISystem>().TriggerPopup(EffectKey);
                for (int i = 0; i < Main.maxNPCs; i++)
                    if (Main.npc[i].active && Main.npc[i].ModNPC is DynamicIsaacNPC dyn)
                        dyn.OverlayKey = EffectKey;
            }
            return true;
        }

        public override bool PreDrawInInventory(SpriteBatch spriteBatch, Vector2 position, Rectangle frame, Color drawColor, Color itemColor, Vector2 origin, float scale)
        {
            string p = $"IsaacCustomPets/Content/Popups/{EffectKey}";
            if (!string.IsNullOrEmpty(EffectKey) && ModContent.HasAsset(p))
            {
                Texture2D tex = ModContent.Request<Texture2D>(p, AssetRequestMode.ImmediateLoad).Value;
                float fit = Math.Min(30f / Math.Max(1, tex.Width), 30f / Math.Max(1, tex.Height));
                spriteBatch.Draw(tex, position, null, drawColor, 0f, tex.Size() * 0.5f, fit, SpriteEffects.None, 0f);
                return false;
            }
            return true;
        }

        public override bool PreDrawInWorld(SpriteBatch spriteBatch, Color lightColor, Color alphaColor, ref float rotation, ref float scale, int whoAmI)
        {
            string p = $"IsaacCustomPets/Content/Popups/{EffectKey}";
            if (!string.IsNullOrEmpty(EffectKey) && ModContent.HasAsset(p))
            {
                Texture2D tex = ModContent.Request<Texture2D>(p, AssetRequestMode.ImmediateLoad).Value;
                spriteBatch.Draw(tex, Item.Center - Main.screenPosition, null, lightColor, rotation, tex.Size() * 0.5f, 1f, SpriteEffects.None, 0f);
                return false;
            }
            return true;
        }

        public override void SaveData(TagCompound tag)
        {
            tag["EffectKey"] = EffectKey;
            tag["EffectLabel"] = EffectLabel;
            tag["IsPopup"] = IsPopup;
        }

        public override void LoadData(TagCompound tag)
        {
            EffectKey = tag.GetString("EffectKey");
            EffectLabel = tag.GetString("EffectLabel");
            IsPopup = tag.GetBool("IsPopup");
            if (!string.IsNullOrEmpty(EffectLabel)) Item.SetNameOverride(EffectLabel);
        }
    }
    public class DynamicIsaacNPC : ModNPC
    {
        public override string Texture => "IsaacCustomPets/Content/UI/IsaacSpawnerTablet";
        public string SpriteKey = "";
        public string OverlayKey = "";
        public int ChosenFrame = 0;
        private int attackCooldown = 0;

        public override void SetStaticDefaults() { Main.npcFrameCount[Type] = 1; }

        public override void SetDefaults()
        {
            NPC.width = 40; NPC.height = 48; NPC.damage = 18; NPC.defense = 10;
            NPC.lifeMax = 500; NPC.HitSound = SoundID.NPCHit1; NPC.DeathSound = SoundID.NPCDeath1;
            NPC.knockBackResist = 0.5f;
        }

        public void Configure(string key, int frame, int mode, string overlay = "")
        {
            SpriteKey = key; OverlayKey = overlay; ChosenFrame = frame; NPC.ai[0] = mode;
            int hash = Math.Abs(key.GetHashCode());
            if (mode == 0) { NPC.friendly = true; NPC.dontTakeDamage = true; NPC.noGravity = true; NPC.noTileCollide = true; NPC.aiStyle = -1; }
            else if (mode == 1) { NPC.friendly = true; NPC.townNPC = true; NPC.lifeMax = 2000; NPC.life = 2000; NPC.aiStyle = 7; AIType = NPCID.Guide; }
            else if (mode == 2)
            {
                NPC.friendly = false; NPC.lifeMax = 650; NPC.life = 650; NPC.damage = 28;
                int arch = hash % 3;
                if (arch == 0) { NPC.aiStyle = 3; AIType = NPCID.Zombie; }
                else if (arch == 1) { NPC.noGravity = true; NPC.aiStyle = 2; AIType = NPCID.DemonEye; }
                else { NPC.aiStyle = 8; AIType = NPCID.DarkCaster; }
            }
            else if (mode == 3)
            {
                NPC.friendly = false; NPC.boss = true; NPC.scale = 1.6f; NPC.lifeMax = 15000; NPC.life = 15000;
                NPC.damage = 55; NPC.noGravity = true; NPC.noTileCollide = true;
                NPC.aiStyle = (hash % 2 == 0) ? 4 : 5;
                AIType = (hash % 2 == 0) ? NPCID.EyeofCthulhu : NPCID.QueenBee;
            }
        }

        public override void AI()
        {
            if (attackCooldown > 0) attackCooldown--;
            if (NPC.ai[0] == 2 || NPC.ai[0] == 3)
            {
                Player targetP = Main.player[Player.FindClosest(NPC.position, NPC.width, NPC.height)];
                if (Vector2.Distance(NPC.Center, targetP.Center) < 360f && attackCooldown == 0 && Main.netMode != NetmodeID.MultiplayerClient)
                {
                    attackCooldown = NPC.ai[0] == 3 ? 45 : 70;
                    Vector2 dir = Vector2.Normalize(targetP.Center - NPC.Center);
                    Projectile.NewProjectile(NPC.GetSource_FromAI(), NPC.Center, dir * 8f, ProjectileID.BloodShot, 16, 1f, Main.myPlayer);
                }
            }
            else
            {
                for (int i = 0; i < Main.maxNPCs; i++)
                {
                    NPC enemy = Main.npc[i];
                    if (enemy.active && !enemy.friendly && enemy.damage > 0 && Vector2.Distance(NPC.Center, enemy.Center) < 320f)
                    {
                        if (attackCooldown == 0 && Main.netMode != NetmodeID.MultiplayerClient)
                        {
                            attackCooldown = 50;
                            Vector2 vel = Vector2.Normalize(enemy.Center - NPC.Center) * 9f;
                            Projectile.NewProjectile(NPC.GetSource_FromAI(), NPC.Center, vel, ProjectileID.BloodShot, 14, 1f, Main.myPlayer);
                        }
                        break;
                    }
                }
            }

            if (NPC.ai[0] == 0)
            {
                Player p = Main.player[Player.FindClosest(NPC.position, NPC.width, NPC.height)];
                int myIndex = 0, totalPets = 0;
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
            }
            else NPC.spriteDirection = NPC.velocity.X >= 0 ? 1 : -1;
        }

        public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor)
        {
            if (string.IsNullOrEmpty(SpriteKey)) return false;
            int count = 1;
            while (count < 6 && ModContent.HasAsset($"IsaacCustomPets/Content/Entities/{SpriteKey}_{count}"))
                count++;
            int frameIdx = (int)(Main.GameUpdateCount / 8 + NPC.whoAmI) % count;
            string path = $"IsaacCustomPets/Content/Entities/{SpriteKey}_{frameIdx}";
            if (!ModContent.HasAsset(path)) path = $"IsaacCustomPets/Content/Entities/{SpriteKey}_0";
            if (!ModContent.HasAsset(path)) return false;

            Texture2D tex = ModContent.Request<Texture2D>(path, AssetRequestMode.ImmediateLoad).Value;
            SpriteEffects fx = NPC.spriteDirection == -1 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
            spriteBatch.Draw(tex, NPC.Center - screenPos, null, drawColor, 0f, tex.Size() * 0.5f, NPC.scale, fx, 0f);

            if (!string.IsNullOrEmpty(OverlayKey))
            {
                string ovPath = $"IsaacCustomPets/Content/Popups/{OverlayKey}";
                if (ModContent.HasAsset(ovPath))
                {
                    Texture2D ovTex = ModContent.Request<Texture2D>(ovPath, AssetRequestMode.ImmediateLoad).Value;
                    spriteBatch.Draw(ovTex, NPC.Center + new Vector2(0f, -14f) - screenPos, null, drawColor, 0f, ovTex.Size() * 0.5f, NPC.scale * 0.9f, fx, 0f);
                }
            }
            return false;
        }
    }
}
