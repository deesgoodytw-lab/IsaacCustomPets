txt = open("Content/UI/DynamicIsaacNPC.cs").read()
start = txt.index("        public override bool PreDraw(")
clean_predraw = """        public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor)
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
            Vector2 origin = tex.Size() * 0.5f;
            spriteBatch.Draw(tex, NPC.Center - screenPos, null, drawColor, 0f, origin, NPC.scale, fx, 0f);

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
"""
open("Content/UI/DynamicIsaacNPC.cs", "w").write(txt[:start] + clean_predraw)
print("Updated DynamicIsaacNPC.cs to play real .anm2 frames!")
