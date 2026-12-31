using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Input;
using ReLogic.Content;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.UI.Elements;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.UI;

namespace IsaacCustomPets
{
    public class LoadoutItem
    {
        public string Key { get; set; } = "";
        public string Overlay { get; set; } = "";
        public int Frame { get; set; } = 0;
        public int Mode { get; set; } = 0;
    }

    public class NamedLoadout
    {
        public string Name { get; set; } = "";
        public List<LoadoutItem> Members { get; set; } = new();
    }

    public class SpawnerUIState : UIState
    {
        private UIPanel panel;
        private UIText selectedText;
        private UIText frameText;
        private UIText pageText;
        private UIText searchLabel;
        private readonly List<UITextPanel<string>> rowButtons = new();
        private readonly List<object> currentItems = new();

        private const int PageSize = 8;
        private int pageIndex = 0;

        private string activeCat = "All";
        private string searchQuery = "";
        private bool typingSearch = false;
        private bool typingLoadoutName = false;
        private string loadoutNameInput = "";

        private SpriteEntry selected;
        private EffectEntry selectedEffect;
        private int selectedFrame = 0;
        private List<NamedLoadout> loadouts = new();

        private string SavePath => Path.Combine(Main.SavePath, "IsaacLoadouts.json");

        public override void OnInitialize()
        {
            LoadLoadouts();

            panel = new UIPanel();
            panel.Width.Set(820f, 0f);
            panel.Height.Set(590f, 0f);
            panel.HAlign = 0.5f;
            panel.VAlign = 0.5f;
            panel.BackgroundColor = new Color(20, 14, 34, 245);
            Append(panel);

            var titleText = new UIText("ISAAC SPAWNER, EFFECTS & LOADOUTS", 1.2f);
            titleText.Top.Set(6f, 0f);
            titleText.HAlign = 0.5f;
            panel.Append(titleText);

            var searchBox = new UIPanel();
            searchBox.Left.Set(10f, 0f);
            searchBox.Top.Set(38f, 0f);
            searchBox.Width.Set(660f, 0f);
            searchBox.Height.Set(42f, 0f);
            searchBox.BackgroundColor = new Color(42, 32, 68, 245);
            searchBox.OnLeftClick += (_, _) =>
            {
                typingSearch = true;
                typingLoadoutName = false;
                Main.clrInput();
                UpdateSearchLabel();
                SoundEngine.PlaySound(SoundID.MenuTick);
            };
            panel.Append(searchBox);

            searchLabel = new UIText("Tap to Search Sprites / Items / Popups / Loadouts...", 0.95f);
            searchLabel.Left.Set(10f, 0f);
            searchLabel.Top.Set(2f, 0f);
            searchBox.Append(searchLabel);

            var clearSearch = new UITextPanel<string>("Clear", 0.95f);
            clearSearch.Left.Set(680f, 0f);
            clearSearch.Top.Set(38f, 0f);
            clearSearch.Width.Set(115f, 0f);
            clearSearch.Height.Set(42f, 0f);
            clearSearch.OnLeftClick += (_, _) =>
            {
                searchQuery = "";
                typingSearch = false;
                pageIndex = 0;
                UpdateSearchLabel();
                RebuildList();
                SoundEngine.PlaySound(SoundID.MenuTick);
            };
            panel.Append(clearSearch);

            string[] cats = new[] { "All", "Pets", "Characters", "Enemies", "Bosses", "Effects", "Loadouts" };
            for (int i = 0; i < cats.Length; i++)
            {
                string c = cats[i];
                var btn = new UITextPanel<string>(c, 0.86f);
                btn.Left.Set(10f + i * 113f, 0f);
                btn.Top.Set(88f, 0f);
                btn.Width.Set(108f, 0f);
                btn.Height.Set(40f, 0f);
                btn.OnLeftClick += (_, _) =>
                {
                    activeCat = c;
                    pageIndex = 0;
                    typingSearch = false;
                    typingLoadoutName = false;
                    RebuildList();
                    SoundEngine.PlaySound(SoundID.MenuTick);
                };
                panel.Append(btn);
            }

            for (int i = 0; i < PageSize; i++)
            {
                int slot = i;
                var row = new UITextPanel<string>("", 0.92f);
                row.Left.Set(10f, 0f);
                row.Top.Set(136f + i * 36f, 0f);
                row.Width.Set(785f, 0f);
                row.Height.Set(33f, 0f);
                row.OnLeftClick += (_, _) => OnRowClicked(slot);
                panel.Append(row);
                rowButtons.Add(row);
            }
            var prevPage = new UITextPanel<string>("< Prev Page", 0.88f);
            prevPage.Left.Set(10f, 0f);
            prevPage.Top.Set(430f, 0f);
            prevPage.Width.Set(145f, 0f);
            prevPage.Height.Set(38f, 0f);
            prevPage.OnLeftClick += (_, _) => { if (pageIndex > 0) { pageIndex--; RenderPage(); SoundEngine.PlaySound(SoundID.MenuTick); } };
            panel.Append(prevPage);

            pageText = new UIText("Page 1 / 1", 0.95f);
            pageText.Left.Set(165f, 0f);
            pageText.Top.Set(438f, 0f);
            panel.Append(pageText);

            var nextPage = new UITextPanel<string>("Next Page >", 0.88f);
            nextPage.Left.Set(315f, 0f);
            nextPage.Top.Set(430f, 0f);
            nextPage.Width.Set(145f, 0f);
            nextPage.Height.Set(38f, 0f);
            nextPage.OnLeftClick += (_, _) =>
            {
                int maxPage = Math.Max(0, (currentItems.Count - 1) / PageSize);
                if (pageIndex < maxPage) { pageIndex++; RenderPage(); SoundEngine.PlaySound(SoundID.MenuTick); }
            };
            panel.Append(nextPage);

            var popupBtn = new UITextPanel<string>("Popup On Screen", 0.86f);
            popupBtn.Left.Set(470f, 0f);
            popupBtn.Top.Set(430f, 0f);
            popupBtn.Width.Set(165f, 0f);
            popupBtn.Height.Set(38f, 0f);
            popupBtn.OnLeftClick += (_, _) =>
            {
                if (selectedEffect != null)
                {
                    ModContent.GetInstance<SpawnerUISystem>().TriggerPopup(selectedEffect.Key);
                    SoundEngine.PlaySound(SoundID.Item4);
                }
            };
            panel.Append(popupBtn);

            var saveLoadoutBtn = new UITextPanel<string>("Save Squad...", 0.86f);
            saveLoadoutBtn.Left.Set(645f, 0f);
            saveLoadoutBtn.Top.Set(430f, 0f);
            saveLoadoutBtn.Width.Set(150f, 0f);
            saveLoadoutBtn.Height.Set(38f, 0f);
            saveLoadoutBtn.OnLeftClick += (_, _) =>
            {
                typingLoadoutName = true;
                typingSearch = false;
                loadoutNameInput = $"Squad {loadouts.Count + 1}";
                Main.clrInput();
                selectedText.SetText($"Type Name & Press Enter: {loadoutNameInput}_");
                SoundEngine.PlaySound(SoundID.MenuTick);
            };
            panel.Append(saveLoadoutBtn);

            selected = SpriteRegistry.All.FirstOrDefault();
            selectedText = new UIText(selected != null ? $"Selected: {selected.Label}" : "No Sprites", 0.92f);
            selectedText.Left.Set(12f, 0f);
            selectedText.Top.Set(476f, 0f);
            panel.Append(selectedText);

            var clearEffectBtn = new UITextPanel<string>("No Item", 0.85f);
            clearEffectBtn.Left.Set(385f, 0f);
            clearEffectBtn.Top.Set(472f, 0f);
            clearEffectBtn.Width.Set(90f, 0f);
            clearEffectBtn.Height.Set(36f, 0f);
            clearEffectBtn.OnLeftClick += (_, _) => { selectedEffect = null; UpdateLabels(); SoundEngine.PlaySound(SoundID.MenuTick); };
            panel.Append(clearEffectBtn);

            var prevBtn = new UITextPanel<string>("< View", 0.85f);
            prevBtn.Left.Set(485f, 0f);
            prevBtn.Top.Set(472f, 0f);
            prevBtn.Width.Set(95f, 0f);
            prevBtn.Height.Set(36f, 0f);
            prevBtn.OnLeftClick += (_, _) => ChangeFrame(-1);
            panel.Append(prevBtn);

            frameText = new UIText("View: Auto", 0.9f);
            frameText.Left.Set(590f, 0f);
            frameText.Top.Set(478f, 0f);
            panel.Append(frameText);

            var nextBtn = new UITextPanel<string>("View >", 0.85f);
            nextBtn.Left.Set(700f, 0f);
            nextBtn.Top.Set(472f, 0f);
            nextBtn.Width.Set(95f, 0f);
            nextBtn.Height.Set(36f, 0f);
            nextBtn.OnLeftClick += (_, _) => ChangeFrame(1);
            panel.Append(nextBtn);

            var btnPet = new UITextPanel<string>("+ Pet", 0.92f);
            btnPet.Left.Set(10f, 0f);
            btnPet.Top.Set(518f, 0f);
            btnPet.Width.Set(120f, 0f);
            btnPet.Height.Set(46f, 0f);
            btnPet.OnLeftClick += (_, _) => SpawnAs(0);
            panel.Append(btnPet);

            var btnFriend = new UITextPanel<string>("+ NPC", 0.92f);
            btnFriend.Left.Set(138f, 0f);
            btnFriend.Top.Set(518f, 0f);
            btnFriend.Width.Set(120f, 0f);
            btnFriend.Height.Set(46f, 0f);
            btnFriend.OnLeftClick += (_, _) => SpawnAs(1);
            panel.Append(btnFriend);

            var btnEnemy = new UITextPanel<string>("+ Enemy", 0.92f);
            btnEnemy.Left.Set(266f, 0f);
            btnEnemy.Top.Set(518f, 0f);
            btnEnemy.Width.Set(130f, 0f);
            btnEnemy.Height.Set(46f, 0f);
            btnEnemy.OnLeftClick += (_, _) => SpawnAs(2);
            panel.Append(btnEnemy);

            var btnBoss = new UITextPanel<string>("+ Boss", 0.92f);
            btnBoss.Left.Set(404f, 0f);
            btnBoss.Top.Set(518f, 0f);
            btnBoss.Width.Set(120f, 0f);
            btnBoss.Height.Set(46f, 0f);
            btnBoss.OnLeftClick += (_, _) => SpawnAs(3);
            panel.Append(btnBoss);

            var btnClear = new UITextPanel<string>("Despawn", 0.92f);
            btnClear.Left.Set(532f, 0f);
            btnClear.Top.Set(518f, 0f);
            btnClear.Width.Set(140f, 0f);
            btnClear.Height.Set(46f, 0f);
            btnClear.OnLeftClick += (_, _) => { DespawnAll(); SoundEngine.PlaySound(SoundID.MenuClose); };
            panel.Append(btnClear);

            var btnClose = new UITextPanel<string>("Close", 0.92f);
            btnClose.Left.Set(680f, 0f);
            btnClose.Top.Set(518f, 0f);
            btnClose.Width.Set(115f, 0f);
            btnClose.Height.Set(46f, 0f);
            btnClose.OnLeftClick += (_, _) => ModContent.GetInstance<SpawnerUISystem>().HideUI();
            panel.Append(btnClose);

            RebuildList();
        }
        public override void Update(GameTime gameTime)
        {
            base.Update(gameTime);
            if (typingSearch)
            {
                Main.LocalPlayer.mouseInterface = true;
                Terraria.GameInput.PlayerInput.WritingText = true;
                Main.instance.HandleIME();
                string next = Main.GetInputText(searchQuery);
                if (next != searchQuery) { searchQuery = next; pageIndex = 0; UpdateSearchLabel(); RebuildList(); }
                if (Main.keyState.IsKeyDown(Keys.Enter)) { typingSearch = false; UpdateSearchLabel(); }
            }
            else if (typingLoadoutName)
            {
                Main.LocalPlayer.mouseInterface = true;
                Terraria.GameInput.PlayerInput.WritingText = true;
                Main.instance.HandleIME();
                string next = Main.GetInputText(loadoutNameInput);
                if (next != loadoutNameInput) { loadoutNameInput = next; selectedText.SetText($"Type Name & Press Enter: {loadoutNameInput}_"); }
                if (Main.keyState.IsKeyDown(Keys.Enter))
                {
                    typingLoadoutName = false;
                    SaveCurrentLoadout(string.IsNullOrWhiteSpace(loadoutNameInput) ? $"Squad {loadouts.Count + 1}" : loadoutNameInput.Trim());
                }
            }
        }

        private void UpdateSearchLabel()
        {
            if (typingSearch) searchLabel.SetText($"Search: {searchQuery}_");
            else if (!string.IsNullOrEmpty(searchQuery)) searchLabel.SetText($"Search: {searchQuery}");
            else searchLabel.SetText("Tap to Search Sprites / Items / Popups / Loadouts...");
        }

        private void SaveCurrentLoadout(string name)
        {
            var members = new List<LoadoutItem>();
            for (int i = 0; i < Main.maxNPCs; i++)
            {
                NPC n = Main.npc[i];
                if (n.active && n.ModNPC is DynamicIsaacNPC dyn)
                    members.Add(new LoadoutItem { Key = dyn.SpriteKey, Overlay = dyn.OverlayKey, Frame = dyn.ChosenFrame, Mode = (int)n.ai[0] });
            }
            if (members.Count == 0 && selected != null)
                members.Add(new LoadoutItem { Key = selected.Key, Overlay = selectedEffect?.Key ?? "", Frame = selectedFrame, Mode = 0 });

            loadouts.RemoveAll(l => l.Name.Equals(name, StringComparison.OrdinalIgnoreCase));
            loadouts.Add(new NamedLoadout { Name = name, Members = members });
            try { File.WriteAllText(SavePath, JsonSerializer.Serialize(loadouts)); } catch { }
            selectedText.SetText($"Saved Squad: {name} ({members.Count})");
            if (activeCat == "Loadouts") RebuildList();
            SoundEngine.PlaySound(SoundID.Item4);
        }

        private void LoadLoadouts()
        {
            try { if (File.Exists(SavePath)) loadouts = JsonSerializer.Deserialize<List<NamedLoadout>>(File.ReadAllText(SavePath)) ?? new(); }
            catch { loadouts = new(); }
        }

        private void DespawnAll()
        {
            for (int i = 0; i < Main.maxNPCs; i++)
                if (Main.npc[i].active && Main.npc[i].type == ModContent.NPCType<DynamicIsaacNPC>())
                    Main.npc[i].active = false;
        }

        private void RebuildList()
        {
            currentItems.Clear();
            string q = searchQuery.Trim();

            if (activeCat == "Loadouts")
            {
                var filtered = string.IsNullOrEmpty(q) ? loadouts : loadouts.Where(l => l.Name.Contains(q, StringComparison.OrdinalIgnoreCase));
                currentItems.AddRange(filtered);
            }
            else if (activeCat == "Effects")
            {
                var filtered = SpriteRegistry.Effects.AsEnumerable();
                if (!string.IsNullOrEmpty(q))
                    filtered = filtered.Where(e => e.Label.Contains(q, StringComparison.OrdinalIgnoreCase) || e.Kind.Contains(q, StringComparison.OrdinalIgnoreCase) || e.Pack.Contains(q, StringComparison.OrdinalIgnoreCase));
                currentItems.AddRange(filtered);
            }
            else
            {
                var filtered = activeCat == "All" ? SpriteRegistry.All.AsEnumerable() : SpriteRegistry.All.Where(s => s.Category == activeCat);
                if (!string.IsNullOrEmpty(q))
                    filtered = filtered.Where(s => s.Label.Contains(q, StringComparison.OrdinalIgnoreCase) || s.Category.Contains(q, StringComparison.OrdinalIgnoreCase) || s.Pack.Contains(q, StringComparison.OrdinalIgnoreCase));
                currentItems.AddRange(filtered);
            }
            RenderPage();
            UpdateLabels();
        }

        private void RenderPage()
        {
            int totalPages = Math.Max(1, (currentItems.Count + PageSize - 1) / PageSize);
            if (pageIndex >= totalPages) pageIndex = totalPages - 1;
            pageText.SetText($"Page {pageIndex + 1}/{totalPages} ({currentItems.Count})");

            for (int i = 0; i < PageSize; i++)
            {
                int idx = pageIndex * PageSize + i;
                if (idx < currentItems.Count)
                {
                    if (currentItems[idx] is SpriteEntry se)
                        rowButtons[i].SetText($"[{se.Pack} | {se.Category}] {se.Label}");
                    else if (currentItems[idx] is EffectEntry ee)
                        rowButtons[i].SetText($"[{ee.Pack} | {ee.Kind}] {ee.Label} (Tap to Equip/Popup)");
                    else if (currentItems[idx] is NamedLoadout ld)
                        rowButtons[i].SetText($"[Squad] {ld.Name} ({ld.Members.Count} units) - Tap to Summon");
                }
                else rowButtons[i].SetText("---");
            }
        }

        private void OnRowClicked(int slot)
        {
            int idx = pageIndex * PageSize + slot;
            if (idx >= currentItems.Count) return;

            if (currentItems[idx] is SpriteEntry se)
            {
                selected = se;
                selectedFrame = 0;
                UpdateLabels();
                SoundEngine.PlaySound(SoundID.MenuTick);
            }
            else if (currentItems[idx] is EffectEntry ee)
            {
                selectedEffect = ee;
                for (int i = 0; i < Main.maxNPCs; i++)
                    if (Main.npc[i].active && Main.npc[i].ModNPC is DynamicIsaacNPC dyn)
                        dyn.OverlayKey = ee.Key;
                if (ee.Kind == "Popup")
                    ModContent.GetInstance<SpawnerUISystem>().TriggerPopup(ee.Key);
                UpdateLabels();
                SoundEngine.PlaySound(SoundID.MenuTick);
            }
            else if (currentItems[idx] is NamedLoadout ld)
            {
                DespawnAll();
                Player p = Main.LocalPlayer;
                for (int k = 0; k < ld.Members.Count; k++)
                {
                    var m = ld.Members[k];
                    int nIdx = NPC.NewNPC(p.GetSource_ItemUse(p.HeldItem), (int)p.Center.X + (k + 1) * 56 * p.direction, (int)p.Center.Y - 25, ModContent.NPCType<DynamicIsaacNPC>());
                    if (nIdx >= 0 && nIdx < Main.maxNPCs && Main.npc[nIdx].ModNPC is DynamicIsaacNPC dyn)
                        dyn.Configure(m.Key, m.Frame, m.Mode, m.Overlay);
                }
                selectedText.SetText($"Summoned Squad: {ld.Name}");
                SoundEngine.PlaySound(SoundID.Item44);
            }
        }

        private void ChangeFrame(int delta)
        {
            selectedFrame = (selectedFrame + delta + 5) % 5;
            UpdateLabels();
            SoundEngine.PlaySound(SoundID.MenuTick);
        }

        private void UpdateLabels()
        {
            if (selected == null || typingLoadoutName) return;
            string itemTag = selectedEffect != null ? $" + [{selectedEffect.Label}]" : "";
            selectedText.SetText($"Selected: {selected.Label}{itemTag}");
            string[] vNames = new[] { "Auto", "Side", "Front", "Back", "Attack" };
            frameText.SetText($"View: {vNames[selectedFrame % 5]}");
        }

        private void SpawnAs(int mode)
        {
            if (selected == null) return;
            Player p = Main.LocalPlayer;
            int idx = NPC.NewNPC(p.GetSource_ItemUse(p.HeldItem), (int)p.Center.X + 56 * p.direction, (int)p.Center.Y - 25, ModContent.NPCType<DynamicIsaacNPC>());
            if (idx >= 0 && idx < Main.maxNPCs && Main.npc[idx].ModNPC is DynamicIsaacNPC dyn)
                dyn.Configure(selected.Key, selectedFrame, mode, selectedEffect?.Key ?? "");
            SoundEngine.PlaySound(SoundID.Item44);
        }
    }

    public class SpawnerUISystem : ModSystem
    {
        internal UserInterface SpawnerInterface;
        internal SpawnerUIState SpawnerState;
        private string activePopupKey = "";
        private int popupTimer = 0;

        public override void Load()
        {
            if (!Main.dedServ)
            {
                SpawnerState = new SpawnerUIState();
                SpawnerState.Activate();
                SpawnerInterface = new UserInterface();
            }
        }

        public void TriggerPopup(string key)
        {
            activePopupKey = key;
            popupTimer = 180;
        }

        public void ToggleUI()
        {
            if (SpawnerInterface?.CurrentState == null) SpawnerInterface?.SetState(SpawnerState);
            else SpawnerInterface?.SetState(null);
        }

        public void HideUI() => SpawnerInterface?.SetState(null);

        public override void UpdateUI(GameTime gameTime)
        {
            SpawnerInterface?.Update(gameTime);
            if (popupTimer > 0) popupTimer--;
        }

        public override void ModifyInterfaceLayers(List<GameInterfaceLayer> layers)
        {
cat << 'EOF' >> Content/UI/SpawnerUI.cs
            int mouseTextIndex = layers.FindIndex(layer => layer.Name.Equals("Vanilla: Mouse Text"));
            if (mouseTextIndex != -1)
            {
                layers.Insert(mouseTextIndex, new LegacyGameInterfaceLayer(
                    "IsaacCustomPets: Spawner Menu & Screen Popups",
                    delegate
                    {
                        if (popupTimer > 0 && !string.IsNullOrEmpty(activePopupKey))
                        {
                            string pPath = $"IsaacCustomPets/Content/Popups/{activePopupKey}";
                            if (ModContent.HasAsset(pPath))
                            {
                                Texture2D popTex = ModContent.Request<Texture2D>(pPath, AssetRequestMode.ImmediateLoad).Value;
                                Vector2 pos = new Vector2(Main.screenWidth * 0.5f - popTex.Width * 0.5f, 80f);
                                float alpha = Math.Min(1f, popupTimer / 30f);
                                Main.spriteBatch.Draw(popTex, pos, Color.White * alpha);
                            }
                        }
                        if (SpawnerInterface?.CurrentState != null)
                            SpawnerInterface.Draw(Main.spriteBatch, new GameTime());
                        return true;
                    },
                    InterfaceScaleType.UI)
                );
            }
        }
    }
}
