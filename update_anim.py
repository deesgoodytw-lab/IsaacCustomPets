txt = open("Content/UI/DynamicIsaacNPC.cs").read()

old_predraw = """        public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor)
        {
            if (string.IsNullOrEmpty(SpriteKey)) return false;
            string path = $"IsaacCustomPets/Content/Entities/{SpriteKey}";
            if (!ModContent.HasAsset(path)) return false;
            Texture2D tex = ModContent.Request<Texture2D>(path, AssetRequestMode.ImmediateLoad).Value;
            SpriteEffects fx = NPC.spriteDirection == -1 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
            Vector2 origin = tex.Size() * 0.5f;
            spriteBatch.Draw(tex, NPC.Center - screenPos, null, drawColor, NPC.rotation, origin, NPC.scale, fx, 0f);"""

new_predraw = """        public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor)
        {
            if (string.IsNullOrEmpty(SpriteKey)) return false;
            string path = $"IsaacCustomPets/Content/Entities/{SpriteKey}";
            if (!ModContent.HasAsset(path)) return false;
            Texture2D tex = ModContent.Request<Texture2D>(path, AssetRequestMode.ImmediateLoad).Value;
            SpriteEffects fx = NPC.spriteDirection == -1 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
            Vector2 origin = new Vector2(tex.Width * 0.5f, tex.Height * 0.85f);

            // Smooth procedural walk hop, squash-and-stretch, and attack lunge!
            float speed = Math.Abs(NPC.velocity.X);
            float t = (float)(Main.GameUpdateCount * 0.24 + NPC.whoAmI * 1.3);
            float walkCycle = (speed > 0.25f || NPC.ai[0] == 0) ? (float)Math.Abs(Math.Sin(t)) : (float)Math.Abs(Math.Sin(t * 0.35f)) * 0.25f;
            float hopOffset = -walkCycle * (NPC.ai[0] == 0 ? 5f : 7f);
            float stretchX = 1f + (0.08f * (1f - walkCycle));
            float stretchY = 1f - (0.07f * (1f - walkCycle));

            // Attack pulse when firing tears
            if (attackCooldown > 38)
            {
                stretchX *= 1.14f;
                stretchY *= 1.12f;
            }

            Vector2 drawScale = new Vector2(NPC.scale * stretchX, NPC.scale * stretchY);
            Vector2 footPos = NPC.Center + new Vector2(0f, tex.Height * 0.35f + hopOffset) - screenPos;
            spriteBatch.Draw(tex, footPos, null, drawColor, NPC.rotation, origin, drawScale, fx, 0f);"""

assert old_predraw in txt, "Pattern not found"
open("Content/UI/DynamicIsaacNPC.cs", "w").write(txt.replace(old_predraw, new_predraw))
print("Added smooth procedural walk hop, squash-stretch & attack pulse to DynamicIsaacNPC.cs!")
