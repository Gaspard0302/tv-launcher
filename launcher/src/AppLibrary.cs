using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;

public sealed class LibraryApp
{
 public string Name {get;set;}
 public string Id {get;set;}
 public string Asset {get;set;}
 public string Description {get;set;}
 public string Fit {get;set;}="cover";
 public string Background {get;set;}="#FFFFFF";
 public int Width {get;set;}
 public int Height {get;set;}
 public float[] Crop {get;set;}
 public bool Utility {get;set;}
}

public static class AppLibrary
{
 public static List<LibraryApp> Load(string path)
 {
  var apps=JsonSerializer.Deserialize<List<LibraryApp>>(File.ReadAllText(path));
  if(apps==null||apps.Count==0)throw new InvalidDataException("App library is empty.");
  var ids=new HashSet<string>();
  foreach(var app in apps)
  {
   if(string.IsNullOrWhiteSpace(app.Name)||string.IsNullOrWhiteSpace(app.Id)||!ids.Add(app.Id)
      ||string.IsNullOrWhiteSpace(app.Asset)||Path.IsPathRooted(app.Asset)||app.Asset.Contains("..")
      ||app.Width<=0||app.Height<=0)
   throw new InvalidDataException("Invalid app library entry.");
   var crop=app.Crop;
   if(crop!=null&&(crop.Length!=4||!Array.TrueForAll(crop,float.IsFinite)
      ||crop[0]<0||crop[1]<0||crop[2]<=0||crop[3]<=0
      ||crop[0]+crop[2]>1||crop[1]+crop[3]>1))
    throw new InvalidDataException("Invalid artwork crop.");
  }
  return apps;
 }
}
