# 1. Update IsaacRelicOrb so EVERY held item triggers the full-screen popup + shower when used!
npc_txt = open("Content/UI/DynamicIsaacNPC.cs").read()
old_use = """        public override bool? UseItem(Player player)
        {
            if (player.whoAmI == Main.myPlayer && !string.IsNullOrEmpty(EffectKey))
            {
                if (IsPopup)
                    ModContent.GetInstance<SpawnerUISystem>().TriggerPopup(EffectKey);
                for (int i = 0; i < Main.maxNPCs; i++)
                    if (Main.npc[i].active && Main.npc[i].ModNPC is DynamicIsaacNPC dyn)
                        dyn.OverlayKey = EffectKey;
            }
            return true;
        }"""

new_use = """        public override bool? UseItem(Player player)
        {
            if (player.whoAmI == Main.myPlayer && !string.IsNullOrEmpty(EffectKey))
            {
                ModContent.GetInstance<SpawnerUISystem>().TriggerPopup(EffectKey);
                for (int i = 0; i < Main.maxNPCs; i++)
                    if (Main.npc[i].active && Main.npc[i].ModNPC is DynamicIsaacNPC dyn)
                        dyn.OverlayKey = EffectKey;
            }
            return true;
        }"""
assert old_use in npc_txt, "UseItem pattern not found"
open("Content/UI/DynamicIsaacNPC.cs", "w").write(npc_txt.replace(old_use, new_use))

# 2. Update SpawnerUISystem so TriggerPopup plays a giant screen-wide bounce + multi-sprite shower across the screen!
ui_txt = open("Content/UI/SpawnerUI.cs").read()
start = ui_txt.index("                    if (popupTimer > 0 && !string.IsNullOrEmpty(activePopupKey))")
end = ui_txt.index("                    if (SpawnerInterface?.CurrentState != null)")

new_popup_draw = """                    if (popupTimer > 0 && !string.IsNullOrEmpty(activePopupKey))
                    {
                        string pPath = $"IsaacCustomPets/Content/Popups/{activePopupKey}";
                        if (ModContent.HasAsset(pPath))
                        {
                            Texture2D popTex = ModContent.Request<Texture2D>(pPath, AssetRequestMode.ImmediateLoad).Value;
                            float alpha = Math.Min(1f, popupTimer / 30f);
                            float pulse = 1f + (float)Math.Sin((180 - popupTimer) * 0.18f) * 0.12f;

                            // Giant center screen-wide popup!
                            float bigScale = Math.Min((Main.screenWidth * 0.55f) / Math.Max(1, popTex.Width), (Main.screenHeight * 0.55f) / Math.Max(1, popTex.Height)) * pulse;
                            Vector2 centerPos = new Vector2(Main.screenWidth * 0.5f, Main.screenHeight * 0.45f);
                            Main.spriteBatch.Draw(popTex, centerPos, null, Color.White * alpha, 0f, popTex.Size() * 0.5f, bigScale, SpriteEffects.None, 0f);

                            // Shower 10 bouncing copies all across the screen!
                            for (int k = 0; k < 10; k++)
                            {
                                float sx = ((k * 197 + (180 - popupTimer) * (4 + (k % 3))) % (Main.screenWidth + 120)) - 60f;
                                float sy = ((k * 131 + (180 - popupTimer) * (6 + (k % 4))) % (Main.screenHeight + 120)) - 60f;
                                float spin = (180 - popupTimer) * 0.06f * ((k % 2 == 0) ? 1f : -1f);
                                float miniScale = Math.Min(72f / Math.Max(1, popTex.Width), 72f / Math.Max(1, popTex.Height));
                                Main.spriteBatch.Draw(popTex, new Vector2(sx, sy), null, Color.White * (alpha * 0.9f), spin, popTex.Size() * 0.5f, miniScale, SpriteEffects.None, 0f);
                            }
                        }
                    }
"""
open("Content/UI/SpawnerUI.cs", "w").write(ui_txt[:start] + new_popup_draw + ui_txt[end:])
print("Enabled giant screen-wide popup + 10-sprite screen shower on every held item!")
