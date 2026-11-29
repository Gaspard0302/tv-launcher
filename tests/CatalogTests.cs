using System;
using System.IO;

static class CatalogTests
{
    static void Equal(int expected, int actual, string context)
    {
        if (expected != actual) throw new Exception(context + ": expected " + expected + ", got " + actual);
    }
    public static int Main(string[] args)
    {
        var catalog = AppLibrary.Load(args[0]);
        Equal(-1,SettingValues.ReadOrUnavailable(()=>throw new DllNotFoundException()),"unavailable native sound library");
        Equal(-1,SettingValues.ReadOrUnavailable(()=>throw new EntryPointNotFoundException()),"unavailable native sound symbol");
        Equal(24,SettingValues.ReadOrUnavailable(()=>24),"native sound value");
        if(!SettingValues.Equivalent("27","27.0")||SettingValues.Equivalent("27","28"))throw new Exception("Numeric setting verification");
        if(!SettingValues.TryToggle("0",out var toggled)||toggled!="1"||SettingValues.TryToggle("2",out _))throw new Exception("Binary mode guard");
        if(!SettingValues.TryNext("5",0,6,1,out var nextValue)||nextValue!="6")throw new Exception("Seven-option timer");
        if(!SettingValues.TryNext("180",0,180,30,out nextValue)||nextValue!="0")throw new Exception("Minute-based timer wrap");
        if(SettingValues.TryNext("2",0,180,30,out _)||SettingValues.TryNext("0",0,6,double.NaN,out _))throw new Exception("Invalid setting domain accepted");
        if (catalog.Count < 2) throw new Exception("Catalog unexpectedly small");
        // Grid navigation: row 0 is the Home dock, Up from it leaves the grid.
        Equal(-1, HomeItems.Move(12, 2, "Up"), "top row leaves the grid");
        Equal(7, HomeItems.Move(12, 2, "Down"), "down keeps the column");
        Equal(11, HomeItems.Move(12, 9, "Down"), "short last row clamps to last item");
        Equal(4, HomeItems.Move(12, 4, "Right"), "right stops at row end");
        Equal(5, HomeItems.Move(12, 5, "Left"), "left stops at row start");
        Equal(11, HomeItems.Move(12, 11, "Right"), "last item remains selected");
        Equal(11, HomeItems.Move(12, 11, "Down"), "no row below");
        Equal(-1, HomeItems.Move(0, 0, "Down"), "empty grid");
        Equal(6, HomeItems.Move(8, 2, "Down", 4), "settings grid uses four columns");
        for (int count = 1; count < 48; count++)
            for (int item = 0; item < count; item++)
                foreach (var key in new[] {"Left", "Right", "Up", "Down"})
                {
                    int next = HomeItems.Move(count, item, key);
                    if (next < -1 || next >= count) throw new Exception("Out of bounds navigation");
                }
        var keys = new[] {"app:a", "app:b", "app:c", "shortcut:s"};
        var order = HomeItems.Order(keys, new[] {"app:c", "app:gone", "app:c"}, new[] {"shortcut:s", "app:missing"});
        if (string.Join(",", order) != "app:c,shortcut:s,app:a,app:b") throw new Exception("Order merge: " + string.Join(",", order));
        if (string.Join(",", HomeItems.ParseOrder(HomeItems.SerializeOrder(order))) != string.Join(",", order)) throw new Exception("Order round trip");
        var list = new System.Collections.Generic.List<int> {0, 1, 2, 3, 4, 5, 6};
        HomeItems.MoveItem(list, 1, 6);
        if (string.Join("", list) != "0234561") throw new Exception("Move item forward");
        HomeItems.MoveItem(list, 6, 0); HomeItems.MoveItem(list, 2, 99);
        if (string.Join("", list) != "1023456") throw new Exception("Move item back / bounds");
        File.WriteAllText(Path.Combine(Path.GetTempPath(), "qh-channel.json"), "{\"Shortcuts\":[{\"Id\":\"s\",\"Name\":\"S\",\"Kind\":\"app\",\"AppId\":\"tv\",\"Channel\":\"4571\"}]}");
        var channel = HomeItems.Build(new System.Collections.Generic.List<LibraryApp>(), HomeItems.LoadConfig(Path.Combine(Path.GetTempPath(), "qh-channel.json")))[0];
        if (channel.Channel != "4571" || channel.AppId != "tv" || channel.Url != "") throw new Exception("Channel shortcut");
        var now = Weather.Parse("{\"current\":{\"temperature_2m\":13.5,\"weather_code\":2,\"is_day\":0}}");
        if (now.Temperature != 14 || now.Icon != "partly-night" || now.Condition != "Partly cloudy") throw new Exception("Weather parse");
        foreach (int code in new[] {0, 1, 2, 3, 45, 48, 51, 57, 61, 67, 71, 77, 80, 82, 85, 86, 95, 99}) Weather.Describe(code, true);
        if (!Weather.Url(new WeatherPlace {Name = "Paris", Latitude = 48.8566, Longitude = 2.3522}).StartsWith("https://api.open-meteo.com/v1/forecast?latitude=48.8566&longitude=2.3522&")) throw new Exception("Weather url");
        if (args.Length > 1)
        {
            var config = HomeItems.LoadConfig(args[1]);
            var items = HomeItems.Build(catalog, config);
            var itemKeys = new System.Collections.Generic.List<string>();
            foreach (var item in items) itemKeys.Add(item.Key);
            if (HomeItems.Order(itemKeys, null, config.DefaultOrder).Count != items.Count) throw new Exception("Order lost items");
            if (new System.Collections.Generic.HashSet<string>(itemKeys).Count != items.Count) throw new Exception("Duplicate home keys");
        }
        string tmp = Path.GetTempFileName();
        try
        {
            foreach (string json in new[] {
                "[{\"Name\":\"Bad\",\"Id\":\"one\",\"Asset\":\"../escape.svg\",\"Width\":100,\"Height\":50}]",
                "[{\"Name\":\"Bad\",\"Id\":\"one\",\"Asset\":\"ok.svg\",\"Width\":100,\"Height\":50,\"Crop\":[0.8,0,0.4,1]}]",
                "[{\"Name\":\"A\",\"Id\":\"one\",\"Asset\":\"ok.svg\",\"Width\":100,\"Height\":50},{\"Name\":\"B\",\"Id\":\"one\",\"Asset\":\"ok.svg\",\"Width\":100,\"Height\":50}]"
            })
            {
                File.WriteAllText(tmp, json);
                bool rejected = false;
                try { AppLibrary.Load(tmp); } catch (InvalidDataException) { rejected = true; }
                if (!rejected) throw new Exception("Invalid catalog accepted");
            }
            foreach (string json in new[] {
                "{\"Shortcuts\":[{\"Id\":\"a\",\"Name\":\"A\",\"Kind\":\"tv\"}]}",
                "{\"Shortcuts\":[{\"Id\":\"a\",\"Name\":\"A\",\"Kind\":\"web\",\"Url\":\"javascript:alert(1)\"}]}",
                "{\"Shortcuts\":[{\"Id\":\"a\",\"Name\":\"A\",\"Kind\":\"stremio\",\"Asset\":\"../x.svg\"}]}",
                "{\"Shortcuts\":[{\"Id\":\"a\",\"Name\":\"A\",\"Kind\":\"web\"},{\"Id\":\"a\",\"Name\":\"B\",\"Kind\":\"web\"}]}",
                "{\"Shortcuts\":[{\"Id\":\"a\",\"Name\":\"A\",\"Kind\":\"app\"}]}",
                "{\"Shortcuts\":[{\"Id\":\"a\",\"Name\":\"A\",\"Kind\":\"app\",\"AppId\":\"tv\",\"Channel\":\"45;rm\"}]}",
                "{\"Shortcuts\":[{\"Id\":\"a\",\"Name\":\"A\",\"Kind\":\"web\",\"Channel\":\"4571\"}]}",
                "{\"Weather\":{\"Name\":\"Paris\",\"Latitude\":148,\"Longitude\":2}}",
                "{\"Weather\":{\"Latitude\":48,\"Longitude\":2}}",
                "{\"Shortcuts\":[{\"Id\":\"a\",\"Name\":\"A\",\"Kind\":\"web\",\"Logo\":\"/etc/x.png\"}]}"
            })
            {
                File.WriteAllText(tmp, json);
                bool rejected = false;
                try { HomeItems.LoadConfig(tmp); } catch (InvalidDataException) { rejected = true; }
                if (!rejected) throw new Exception("Invalid home config accepted: " + json);
            }
        }
        finally { File.Delete(tmp); }
        Console.WriteLine("Catalog, home config, order and navigation checks passed.");
        return 0;
    }
}
