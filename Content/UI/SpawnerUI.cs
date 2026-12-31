using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Input;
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
        private UIText searchLabel;
        private UIList list;

        private string activeCat = "All";
        private string searchQuery = "";
        private bool typingSearch = false;
        private bool typingLoadoutName = false;
        private string loadoutNameInput = "";

        private SpriteEntry selected;
        private int selectedFrame = 0;
        private List<NamedLoadout> loadouts = new();

        private string SavePath => Path.Combine(Main.SavePath, "IsaacLoadouts.json");

        public override void OnInitialize()
        {
            LoadLoadouts();

            panel = new UIPanel();
            panel.Width.Set(470f, 0f);
            panel.Height.Set(460f, 0f);
            panel.HAlign = 0.5f;
            panel.VAlign = 0.5f;
            panel.BackgroundColor = new Color(22, 16, 36, 238);
            Append(panel);

            var titleText = new UIText("ISAAC SPAWNER & LOADOUTS", 1.05f);
            titleText.Top.Set(4f, 0f);
            titleText.HAlign = 0.5f;
            panel.Append(titleText);

            var searchBox = new UIPanel();
            searchBox.Left.Set(8f, 0f);
            searchBox.Top.Set(28f, 0f);
            searchBox.Width.Set(360f, 0f);
            searchBox.Height.Set(30f, 0f);
            searchBox.BackgroundColor = new Color(40, 30, 62, 240);
            searchBox.OnLeftClick += (_, _) =>
            {
                typingSearch = true;
                typingLoadoutName = false;
                Main.clrInput();
                UpdateSearchLabel();
                SoundEngine.PlaySound(SoundID.MenuTick);
            };
            panel.Append(searchBox);

            searchLabel = new UIText("Tap to Search Sprites/Loadouts...", 0.78f);
            searchLabel.Left.Set(6f, 0f);
            searchLabel.Top.Set(-2f, 0f);
            searchBox.Append(searchLabel);

            var clearSearch = new UITextPanel<string>("Clear", 0.72f);
            clearSearch.Left.Set(374f, 0f);
            clearSearch.Top.Set(26f, 0f);
            clearSearch.OnLeftClick += (_, _) =>
            {
                searchQuery = "";
                typingSearch = false;
                UpdateSearchLabel();
                RebuildList();
                SoundEngine.PlaySound(SoundID.MenuTick);
            };
            panel.Append(clearSearch);

            string[] cats = new[] { "All", "Pets", "Characters", "Enemies", "Bosses", "Loadouts" };
            for (int i = 0; i < cats.Length; i++)
            {
                string c = cats[i];
                var btn = new UITextPanel<string>(c, 0.72f);
                btn.Left.Set(4f + i * 74f, 0f);
                btn.Top.Set(64f, 0f);
                btn.OnLeftClick += (_, _) =>
                {
                    activeCat = c;
                    typingSearch = false;
                    typingLoadoutName = false;
                    RebuildList();
                    SoundEngine.PlaySound(SoundID.MenuTick);
                };
                panel.Append(btn);
            }

            list = new UIList();
            list.Left.Set(8f, 0f);
            list.Top.Set(104f, 0f);
            list.Width.Set(425f, 0f);
            list.Height.Set(210f, 0f);
            list.ListPadding = 4f;
            panel.Append(list);

            var scrollbar = new UIScrollbar();
            scrollbar.Left.Set(436f, 0f);
            scrollbar.Top.Set(104f, 0f);
            scrollbar.Height.Set(210f, 0f);
            panel.Append(scrollbar);
            list.SetScrollbar(scrollbar);

            selected = SpriteRegistry.All.FirstOrDefault();
            selectedText = new UIText(selected != null ? $"Selected: {selected.Label}" : "No Sprites", 0.85f);
            selectedText.Left.Set(10f, 0f);
            selectedText.Top.Set(320f, 0f);
            panel.Append(selectedText);

            var prevBtn = new UITextPanel<string>("< Pose", 0.75f);
            prevBtn.Left.Set(10f, 0f);
            prevBtn.Top.Set(346f, 0f);
            prevBtn.OnLeftClick += (_, _) => ChangeFrame(-1);
            panel.Append(prevBtn);

            frameText = new UIText("Pose: 1 / 1", 0.8f);
            frameText.Left.Set(90f, 0f);
            frameText.Top.Set(352f, 0f);
            panel.Append(frameText);

            var nextBtn = new UITextPanel<string>("Pose >", 0.75f);
            nextBtn.Left.Set(180f, 0f);
            nextBtn.Top.Set(346f, 0f);
            nextBtn.OnLeftClick += (_, _) => ChangeFrame(1);
            panel.Append(nextBtn);

            var saveLoadoutBtn = new UITextPanel<string>("Save Squad As...", 0.75f);
            saveLoadoutBtn.Left.Set(270f, 0f);
            saveLoadoutBtn.Top.Set(346f, 0f);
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
            var btnPet = new UITextPanel<string>("+ Pet", 0.74f);
            btnPet.Left.Set(6f, 0f);
            btnPet.Top.Set(392f, 0f);
            btnPet.OnLeftClick += (_, _) => SpawnAs(0);
            panel.Append(btnPet);

            var btnFriend = new UITextPanel<string>("+ NPC", 0.74f);
            btnFriend.Left.Set(70f, 0f);
            btnFriend.Top.Set(392f, 0f);
            btnFriend.OnLeftClick += (_, _) => SpawnAs(1);
            panel.Append(btnFriend);

            var btnEnemy = new UITextPanel<string>("+ Enemy", 0.74f);
            btnEnemy.Left.Set(136f, 0f);
            btnEnemy.Top.Set(392f, 0f);
            btnEnemy.OnLeftClick += (_, _) => SpawnAs(2);
            panel.Append(btnEnemy);

            var btnBoss = new UITextPanel<string>("+ Boss", 0.74f);
            btnBoss.Left.Set(216f, 0f);
            btnBoss.Top.Set(392f, 0f);
            btnBoss.OnLeftClick += (_, _) => SpawnAs(3);
            panel.Append(btnBoss);

            var btnClear = new UITextPanel<string>("Despawn", 0.74f);
            btnClear.Left.Set(288f, 0f);
            btnClear.Top.Set(392f, 0f);
            btnClear.OnLeftClick += (_, _) =>
            {
                DespawnAll();
                SoundEngine.PlaySound(SoundID.MenuClose);
            };
            panel.Append(btnClear);

            var btnClose = new UITextPanel<string>("X", 0.74f);
            btnClose.Left.Set(374f, 0f);
            btnClose.Top.Set(392f, 0f);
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
                if (next != searchQuery)
                {
                    searchQuery = next;
                    UpdateSearchLabel();
                    RebuildList();
                }
                if (Main.keyState.IsKeyDown(Keys.Enter))
                {
                    typingSearch = false;
                    UpdateSearchLabel();
                }
            }
            else if (typingLoadoutName)
            {
                Main.LocalPlayer.mouseInterface = true;
                Terraria.GameInput.PlayerInput.WritingText = true;
                Main.instance.HandleIME();
                string next = Main.GetInputText(loadoutNameInput);
                if (next != loadoutNameInput)
                {
                    loadoutNameInput = next;
                    selectedText.SetText($"Type Name & Press Enter: {loadoutNameInput}_");
                }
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
            else searchLabel.SetText("Tap to Search Sprites/Loadouts...");
        }
        private void SaveCurrentLoadout(string name)
        {
            var members = new List<LoadoutItem>();
            for (int i = 0; i < Main.maxNPCs; i++)
            {
                NPC n = Main.npc[i];
                if (n.active && n.ModNPC is DynamicIsaacNPC dyn)
                    members.Add(new LoadoutItem { Key = dyn.SpriteKey, Frame = dyn.ChosenFrame, Mode = (int)n.ai[0] });
            }
            if (members.Count == 0 && selected != null)
                members.Add(new LoadoutItem { Key = selected.Key, Frame = selectedFrame, Mode = 0 });

            loadouts.RemoveAll(l => l.Name.Equals(name, StringComparison.OrdinalIgnoreCase));
            loadouts.Add(new NamedLoadout { Name = name, Members = members });
            try { File.WriteAllText(SavePath, JsonSerializer.Serialize(loadouts)); } catch { }
            selectedText.SetText($"Saved Loadout: {name} ({members.Count})");
            if (activeCat == "Loadouts") RebuildList();
            SoundEngine.PlaySound(SoundID.Item4);
        }

        private void LoadLoadouts()
        {
            try
            {
                if (File.Exists(SavePath))
                    loadouts = JsonSerializer.Deserialize<List<NamedLoadout>>(File.ReadAllText(SavePath)) ?? new();
            }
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
            list.Clear();
            string q = searchQuery.Trim();

            if (activeCat == "Loadouts")
            {
                var filteredLoadouts = string.IsNullOrEmpty(q)
                    ? loadouts
                    : loadouts.Where(l => l.Name.Contains(q, StringComparison.OrdinalIgnoreCase));

                foreach (var ld in filteredLoadouts)
                {
                    var row = new UITextPanel<string>($"[Loadout] {ld.Name} ({ld.Members.Count} units) - Tap to Summon", 0.76f);
                    row.Width.Set(415f, 0f);
                    row.OnLeftClick += (_, _) =>
                    {
                        DespawnAll();
                        Player p = Main.LocalPlayer;
                        for (int k = 0; k < ld.Members.Count; k++)
                        {
                            var m = ld.Members[k];
                            int idx = NPC.NewNPC(p.GetSource_ItemUse(p.HeldItem), (int)p.Center.X + (k + 1) * 52 * p.direction, (int)p.Center.Y - 25, ModContent.NPCType<DynamicIsaacNPC>());
                            if (idx >= 0 && idx < Main.maxNPCs && Main.npc[idx].ModNPC is DynamicIsaacNPC dyn)
                                dyn.Configure(m.Key, m.Frame, m.Mode);
                        }
                        selectedText.SetText($"Summoned Loadout: {ld.Name}");
                        SoundEngine.PlaySound(SoundID.Item44);
                    };
                    list.Add(row);
                }
                return;
            }

            var filtered = activeCat == "All" ? SpriteRegistry.All.AsEnumerable() : SpriteRegistry.All.Where(s => s.Category == activeCat);
            if (!string.IsNullOrEmpty(q))
                filtered = filtered.Where(s => s.Label.Contains(q, StringComparison.OrdinalIgnoreCase) || s.Category.Contains(q, StringComparison.OrdinalIgnoreCase) || s.Pack.Contains(q, StringComparison.OrdinalIgnoreCase));

            foreach (var entry in filtered)
            {
                var row = new UITextPanel<string>($"[{entry.Pack} | {entry.Category}] {entry.Label} ({entry.Frames} poses)", 0.78f);
                row.Width.Set(415f, 0f);
                row.OnLeftClick += (_, _) =>
                {
                    selected = entry;
                    selectedFrame = 0;
                    UpdateLabels();
                    SoundEngine.PlaySound(SoundID.MenuTick);
                };
                list.Add(row);
            }
            UpdateLabels();
        }

        private void ChangeFrame(int delta)
        {
            if (selected == null) return;
            selectedFrame = (selectedFrame + delta + selected.Frames) % selected.Frames;
            UpdateLabels();
            SoundEngine.PlaySound(SoundID.MenuTick);
        }

        private void UpdateLabels()
        {
            if (selected == null || typingLoadoutName) return;
            selectedText.SetText($"Selected: {selected.Label}");
            frameText.SetText($"Pose: {selectedFrame + 1} / {selected.Frames}");
        }

        private void SpawnAs(int mode)
        {
            if (selected == null) return;
            Player p = Main.LocalPlayer;
            int idx = NPC.NewNPC(p.GetSource_ItemUse(p.HeldItem), (int)p.Center.X + 52 * p.direction, (int)p.Center.Y - 25, ModContent.NPCType<DynamicIsaacNPC>());
            if (idx >= 0 && idx < Main.maxNPCs && Main.npc[idx].ModNPC is DynamicIsaacNPC dyn)
                dyn.Configure(selected.Key, selectedFrame, mode);
            SoundEngine.PlaySound(SoundID.Item44);
        }
    }

    public class SpawnerUISystem : ModSystem
    {
        internal UserInterface SpawnerInterface;
        internal SpawnerUIState SpawnerState;

        public override void Load()
        {
            if (!Main.dedServ)
            {
                SpawnerState = new SpawnerUIState();
                SpawnerState.Activate();
                SpawnerInterface = new UserInterface();
            }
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
        }

        public override void ModifyInterfaceLayers(List<GameInterfaceLayer> layers)
        {
            int mouseTextIndex = layers.FindIndex(layer => layer.Name.Equals("Vanilla: Mouse Text"));
            if (mouseTextIndex != -1)
            {
                layers.Insert(mouseTextIndex, new LegacyGameInterfaceLayer(
                    "IsaacCustomPets: Spawner Menu",
                    delegate
                    {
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
