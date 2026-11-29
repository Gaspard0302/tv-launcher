using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Net.Http;
using System.Runtime.InteropServices;
using Tizen.NUI;
using Tizen.NUI.BaseComponents;
using Tizen.Applications;

public sealed class QuietHome : NUIApplication
{
 const string Root="/opt/usr/apps/com.samsung.tv.bixby-promotion/res/quiet-home/";
 const string StremioApp="IkWsFHtOY9.Stremio";
 const string TvPlusApp="HEPsqFNie0.tvplusstandalone";
 const string BrowserApp="org.tizen.browser";
 const string StateFile="/tmp/quiet-home-state.txt";
 const string OrderFile="order.txt";
 // One grid: row 0 is the Home dock, the rows below are the full list.
 const int CardW=320,CardH=180,Gap=40,Margin=80,Row0=770,Pitch=250,Section=70;
 const int MotionMs=380,WallpaperSeconds=90,WallpaperFadeMs=2400,WeatherMinutes=30;
 sealed class Tile
 {
  public HomeItem Item; public View Holder,Face,Shadow; public TextLabel Label; public ImageView Art;
  public float X=float.NaN,Y,Scale,ShadowOpacity,LabelOpacity,FaceOpacity;
 }
 sealed class SettingSlot { public View Card; public TextLabel Value; public string Name,Action; }
 readonly List<Tile> tiles=new List<Tile>();
 HashSet<Tile> moving=new HashSet<Tile>();
 readonly List<SettingSlot> settingSlots=new List<SettingSlot>();
 List<LibraryApp> library=new List<LibraryApp>();
 HomeConfig config=new HomeConfig();
 string libraryError="",configError="",orderError="",weatherState="",weatherError="";
 View weatherRow;ImageView weatherIcon;TextLabel weatherText;Tizen.NUI.Timer weatherTimer;
 DateTime weatherAt=DateTime.MinValue;bool weatherBusy;
 static readonly HttpClient http=new HttpClient{Timeout=TimeSpan.FromSeconds(12)};
 View stage,bar,settingsRoot,wallLayer,listDim;
 ImageView wallCurrent,wallNext;
 List<string> wallpapers=new List<string>();
 int wallIndex;
 Tizen.NUI.Timer wallTimer;
 Animation wallFade;
 View[] pills;TextLabel[] pillLabels;
 TextLabel clock,date,onHomeHeader,allHeader,notice,settingsDetail,settingsNotice;
 Animation motion,settingsMotion,settingsFade;
 AlphaFunction ease;
 bool fontLoaded,inBar,arranging,holding;
 int focus,pill,settingFocus;
 Tizen.NUI.Timer clockTimer;
 string editing="";
 long buildMilliseconds;
 int currentVolume, currentMute;
 readonly Dictionary<string,string> settingValues=new Dictionary<string,string>();
 readonly Dictionary<string,string> settingNames=new Dictionary<string,string>();
 readonly Dictionary<string,bool> settingEnabled=new Dictionary<string,bool>();
 double brightnessMin,brightnessMax=50,brightnessStep=1;
 string lastKey="";
 long lastKeyAt;
 readonly Color ink=new Color(0.114f,0.114f,0.122f,1);
 readonly Color white=new Color(1,1,1,1);
 readonly Color soft=new Color(1,1,1,.62f);
 readonly Color warm=new Color(1,.78f,.42f,1);
 [DllImport("libcapi-appfw-app-control.so.0")] static extern int app_control_create(out IntPtr app);
 [DllImport("libcapi-appfw-app-control.so.0")] static extern int app_control_set_app_id(IntPtr app,string id);
 [DllImport("libcapi-appfw-app-control.so.0")] static extern int app_control_set_operation(IntPtr app,string operation);
 [DllImport("libcapi-appfw-app-control.so.0")] static extern int app_control_set_uri(IntPtr app,string uri);
 [DllImport("libcapi-appfw-app-control.so.0")] static extern int app_control_add_extra_data(IntPtr app,string key,string value);
 [DllImport("libcapi-appfw-app-control.so.0")] static extern int app_control_send_launch_request(IntPtr app,IntPtr cb,IntPtr data);
 [DllImport("libcapi-appfw-app-control.so.0")] static extern int app_control_destroy(IntPtr app);
 [DllImport("libcapi-media-sound-manager-tv.so.0")] static extern int sound_manager_get_master_volume(out int value);
 [DllImport("libcapi-media-sound-manager-tv.so.0")] static extern int sound_manager_set_master_volume(int value);
 [DllImport("libcapi-media-sound-manager-tv.so.0")] static extern int sound_manager_get_master_mute(out int value);
 [DllImport("libcapi-media-sound-manager-tv.so.0")] static extern int sound_manager_set_master_mute(int value);
 [DllImport("libsettings-api.so")] static extern bool CSharpGetItemValue(string id,out string name,out string value);
 [DllImport("libsettings-api.so")] static extern bool CSharpSetItemValue(string id,string value);
 [DllImport("libsettings-api.so")] static extern bool CSharpGetItemEnable(string id,out bool enabled);
 [DllImport("libsettings-api.so")] static extern bool CSharpGetItemMinMaxStepValue(string id,out double min,out double max,out double step);

 protected override void OnCreate()
 {
  base.OnCreate();
  try{fontLoaded=FontClient.Instance.AddCustomFontDirectory(Root+"fonts");}catch{fontLoaded=false;}
  try{library=AppLibrary.Load(Root+"apps.json");}catch(Exception ex){libraryError=ex.Message;}
  try{config=HomeItems.LoadConfig(Root+"home.json");}catch(Exception ex){configError=ex.Message;}
  ease=new AlphaFunction(new Vector2(.2f,.9f),new Vector2(.25f,1f));
  Window.Default.BackgroundColor=new Color(.035f,.035f,.045f,1);
  Window.Default.Title="Quiet Home";Window.Default.KeyEvent+=OnKey;
  BuildGrid();
  clockTimer=new Tizen.NUI.Timer(30000);
  clockTimer.Tick+=(s,e)=>{RefreshClock();return true;};clockTimer.Start();
  wallTimer=new Tizen.NUI.Timer(WallpaperSeconds*1000);
  wallTimer.Tick+=(s,e)=>{try{NextWallpaper();}catch{}return true;};if(wallpapers.Count>1)wallTimer.Start();
  weatherTimer=new Tizen.NUI.Timer(WeatherMinutes*60000);
  weatherTimer.Tick+=(s,e)=>{RefreshWeather();return true;};
  if(config.Weather!=null){weatherTimer.Start();RefreshWeather();}
  WriteState("created");
 }
 protected override void OnResume(){base.OnResume();try{clockTimer?.Start();if(wallpapers.Count>1)wallTimer?.Start();RefreshClock();if(config.Weather!=null){weatherTimer?.Start();if(DateTime.UtcNow-weatherAt>TimeSpan.FromMinutes(WeatherMinutes))RefreshWeather();}if(settingsRoot!=null){RefreshSettings();UpdateSettings(false);}WriteState("resumed");}catch(Exception ex){ShowError(ex.Message);}}
 protected override void OnAppControlReceived(AppControlReceivedEventArgs e)
 {
  base.OnAppControlReceived(e);
  try{
   string requested;e.ReceivedAppControl.ExtraData.TryGet("quiet_page",out requested);
   if(requested=="settings")OpenSettings("settings_request");
   else if(requested=="apps"){CloseSettings();StopArranging();inBar=false;focus=tiles.Count>HomeItems.Columns?HomeItems.Columns:0;ApplyFocus(false);WriteState("apps_request");}
   else Home("home_request");
  }catch(Exception ex){ShowError(ex.Message);}
 }
 protected override void OnPause(){base.OnPause();editing="";StopArranging();clockTimer?.Stop();wallTimer?.Stop();weatherTimer?.Stop();WriteState("paused");}
 void Home(string activity){clockTimer?.Start();CloseSettings();StopArranging();inBar=false;focus=0;RefreshClock();ApplyFocus(false);WriteState(activity);}
 void RefreshClock(){try{if(clock!=null)clock.Text=DateTime.Now.ToString("HH:mm");if(date!=null)date.Text=DateTime.Now.ToString("dddd d MMMM",CultureInfo.CurrentCulture);}catch{}}
 TextLabel Label(string text,int x,int y,int w,int h,float size,Color color,string face="Medium")
 {return new TextLabel{Text=text,Position2D=new Position2D(x,y),Size2D=new Size2D(w,h),PixelSize=size,FontFamily="Quiet Inter "+face,TextColor=color,VerticalAlignment=VerticalAlignment.Center};}
 static int RowTop(int row)=>Row0+row*Pitch+(row>0?Section:0);
 int RowOf(int index)=>index/HomeItems.Columns;
 // Home keeps the stage at rest; deeper rows scroll so the focused row sits
 // in the upper middle, without scrolling past the last row.
 float ScrollFor(int row)
 {
  if(row<=0)return 0;
  int lastRow=Math.Max(1,RowOf(Math.Max(0,tiles.Count-1)));
  float limit=Math.Min(1040-(RowTop(lastRow)+CardH+60),560-RowTop(1));
  return Math.Max(560-RowTop(row),limit);
 }

 void BuildGrid()
 {
  var stopwatch=Stopwatch.StartNew();
  wallLayer=new View{Size2D=new Size2D(1920,1080)};Window.Default.Add(wallLayer);
  LoadWallpapers();
  // Darkens the top-left (clock) and bottom (dock) so text stays readable on
  // any photo; listDim deepens it while browsing the full list.
  Window.Default.Add(new ImageView{ResourceUrl=Root+"scrim.svg",Size2D=new Size2D(1920,1080)});
  listDim=new View{Size2D=new Size2D(1920,1080),BackgroundColor=new Color(0,0,0,1),Opacity=0};Window.Default.Add(listDim);
  stage=new View{Size2D=new Size2D(1920,1080)};Window.Default.Add(stage);
  clock=Label("",Margin-4,52,900,130,112,white,"Display");stage.Add(clock);
  // With weather configured, its line sits between the clock and the date.
  int dateTop=config.Weather!=null?232:180;
  if(config.Weather!=null){
   weatherRow=new View{Position2D=new Position2D(Margin,182),Size2D=new Size2D(900,44),Opacity=0};
   weatherIcon=new ImageView{Position2D=new Position2D(0,2),Size2D=new Size2D(40,40)};weatherRow.Add(weatherIcon);
   weatherText=Label("",54,0,840,44,30,white);weatherRow.Add(weatherText);stage.Add(weatherRow);
  }
  date=Label("",Margin,dateTop,900,44,30,soft);stage.Add(date);RefreshClock();
  onHomeHeader=Label("On Home",Margin,Row0-62,800,40,26,soft,"Semibold");onHomeHeader.Opacity=0;stage.Add(onHomeHeader);
  allHeader=Label("All apps",Margin,RowTop(1)-62,800,40,26,soft,"Semibold");stage.Add(allHeader);
  var items=HomeItems.Build(library,config);var byKey=new Dictionary<string,HomeItem>();
  foreach(var item in items)byKey[item.Key]=item;
  var order=HomeItems.Order(items.Select(i=>i.Key).ToList(),LoadSavedOrder(),config.DefaultOrder);
  foreach(var key in order)tiles.Add(CreateTile(byKey[key]));
  if(tiles.Count==0)stage.Add(Label("Apps could not be loaded.",Margin,Row0,1500,70,32,white));
  bar=new View{Position2D=new Position2D(1450,70),Size2D=new Size2D(390,60)};Window.Default.Add(bar);
  string[] names={"Arrange","Settings"};pills=new View[2];pillLabels=new TextLabel[2];
  for(int i=0;i<2;i++){
   pills[i]=new View{Position2D=new Position2D(i*200,0),Size2D=new Size2D(190,60),CornerRadius=new Vector4(30,30,30,30),PivotPoint=new Position(.5f,.5f,.5f)};
   pillLabels[i]=Label(names[i],0,0,190,60,24,white,"Semibold");pillLabels[i].HorizontalAlignment=HorizontalAlignment.Center;
   pills[i].Add(pillLabels[i]);bar.Add(pills[i]);
  }
  notice=Label("",520,74,880,52,24,warm,"Semibold");notice.HorizontalAlignment=HorizontalAlignment.Center;Window.Default.Add(notice);
  if(configError!="")ShowError("Shortcuts could not be loaded. Check home.json.");
  focus=0;ApplyFocus(false);
  buildMilliseconds=stopwatch.ElapsedMilliseconds;WriteState("grid_ready");
 }
 Tile CreateTile(HomeItem item)
 {
  var t=new Tile{Item=item};
  t.Holder=new View{Size2D=new Size2D(CardW,CardH),PivotPoint=new Position(.5f,.5f,.5f),PositionUsesPivotPoint=true};
  t.Shadow=new ImageView{ResourceUrl=Root+"shadow-card.svg",Position2D=new Position2D(-40,-18),Size2D=new Size2D(400,260),Opacity=0};
  t.Face=new View{Size2D=new Size2D(CardW,CardH),BackgroundColor=HexColor(item.Background),CornerRadius=new Vector4(20,20,20,20)};
  t.Holder.Add(t.Shadow);t.Holder.Add(t.Face);
  if(item.App!=null){
   if(item.App.Utility)t.Face.Add(new ImageView{ResourceUrl=Root+"symbol-settings.png",Color=ink,Position2D=new Position2D(CardW/2-34,CardH/2-34),Size2D=new Size2D(68,68)});
   else t.Art=AppArtwork(item.App);
  }else{
   string asset=Exists(item.Asset)?item.Asset:item.Kind=="web"?"tile-web.svg":"tile-stremio.svg";
   t.Art=new ImageView{ResourceUrl=Root+asset,Size2D=new Size2D(CardW,CardH),FittingMode=FittingModeType.ScaleToFill,
    SamplingMode=SamplingModeType.BoxThenLanczos,DesiredWidth=CardW*2,DesiredHeight=CardH*2,CornerRadius=new Vector4(20,20,20,20)};
  }
  if(t.Art!=null)t.Face.Add(t.Art);
  if(item.Shortcut!=null){
   bool logo=Exists(item.Logo),center=logo&&item.Shortcut.CenterLogo;
   // A centred logo sits on the card like an app icon, so it needs no scrim.
   if(!center&&(logo||!item.Shortcut.HideName))t.Face.Add(new ImageView{ResourceUrl=Root+"scrim-card.svg",Size2D=new Size2D(CardW,CardH)});
   if(center)t.Face.Add(new ImageView{ResourceUrl=Root+item.Logo,Position2D=new Position2D(40,45),Size2D=new Size2D(CardW-80,CardH-90),
    FittingMode=FittingModeType.ShrinkToFit,SamplingMode=SamplingModeType.BoxThenLanczos,DesiredWidth=(CardW-80)*2,DesiredHeight=(CardH-90)*2});
   else if(logo)t.Face.Add(new ImageView{ResourceUrl=Root+item.Logo,Position2D=new Position2D(22,CardH-86),Size2D=new Size2D(190,66),
    FittingMode=FittingModeType.ShrinkToFit,SamplingMode=SamplingModeType.BoxThenLanczos,DesiredWidth=380,DesiredHeight=132});
   else if(!item.Shortcut.HideName){
    if(item.Caption!="")t.Face.Add(Label(item.Caption.ToUpperInvariant(),26,CardH-92,CardW-52,30,18,new Color(1,1,1,.78f),"Semibold"));
    var name=Label(item.Name,24,CardH-64,CardW-48,48,item.Name.Length>18?28:34,white,"Semibold");t.Face.Add(name);
   }
  }
  t.Label=Label(item.Name,-20,CardH+16,CardW+40,38,25,white);t.Label.HorizontalAlignment=HorizontalAlignment.Center;t.Label.Opacity=0;
  t.Holder.Add(t.Label);stage.Add(t.Holder);
  return t;
 }
 static bool Exists(string asset){try{return asset!=null&&File.Exists(Root+asset);}catch{return false;}}
 void LoadWallpapers()
 {
  try{
   var dir=Root+"wallpapers";
   if(Directory.Exists(dir))wallpapers=Directory.GetFiles(dir,"*.jpg").OrderBy(f=>f,StringComparer.Ordinal).ToList();
  }catch{wallpapers.Clear();}
  if(wallpapers.Count==0)return;
  wallIndex=new Random().Next(wallpapers.Count);
  wallCurrent=WallpaperView(wallpapers[wallIndex]);wallCurrent.Opacity=1;wallLayer.Add(wallCurrent);
 }
 ImageView WallpaperView(string path)=>new ImageView{ResourceUrl=path,Size2D=new Size2D(1920,1080),Opacity=0,
  DesiredWidth=1920,DesiredHeight=1080,ReleasePolicy=ReleasePolicyType.Destroyed};
 // Fade the next photo in only once it has decoded, then release the old one
 // so at most two full-screen textures are ever alive.
 void NextWallpaper()
 {
  if(wallpapers.Count<2||wallNext!=null||settingsRoot!=null)return;
  wallIndex=(wallIndex+1)%wallpapers.Count;
  var next=WallpaperView(wallpapers[wallIndex]);wallNext=next;
  next.ResourceReady+=(s,e)=>{
   if(wallNext!=next)return;
   wallFade=new Animation(WallpaperFadeMs);wallFade.AnimateTo(next,"Opacity",1f,new AlphaFunction(AlphaFunction.BuiltinFunctions.EaseInOut));
   wallFade.Finished+=(s2,e2)=>{
    var old=wallCurrent;wallCurrent=next;wallNext=null;
    if(old!=null){wallLayer.Remove(old);old.Dispose();}
    wallFade?.Dispose();wallFade=null;WriteState("wallpaper");
   };
   wallFade.Play();
  };
  wallLayer.Add(next);
 }
 ImageView AppArtwork(LibraryApp app)
 {
  int w=CardW,h=CardH;bool cover=app.Fit=="cover",full=cover||app.Fit=="contain-full";
  int iw=full?w:w-60,ih=full?h:h-44;var crop=app.Crop;
  float cropWidth=crop==null?1:crop[2],cropHeight=crop==null?1:crop[3];
  var image=new ImageView{
   Position2D=new Position2D((w-iw)/2,(h-ih)/2),Size2D=new Size2D(iw,ih),
   FittingMode=cover?FittingModeType.ScaleToFill:FittingModeType.ShrinkToFit,
   SamplingMode=SamplingModeType.BoxThenLanczos,
   DesiredWidth=(int)Math.Ceiling(iw*2/cropWidth),DesiredHeight=(int)Math.Ceiling(ih*2/cropHeight),
   CornerRadius=new Vector4(20,20,20,20)};
  if(crop!=null)image.PixelArea=new RelativeVector4(crop[0],crop[1],crop[2],crop[3]);
  image.ResourceUrl=Root+app.Asset;
  return image;
 }
 Color HexColor(string hex)
 {
  try{int n=Convert.ToInt32(hex.TrimStart('#'),16);return new Color(((n>>16)&255)/255f,((n>>8)&255)/255f,(n&255)/255f,1);}
  catch{return new Color(.3f,.3f,.35f,1);}
 }
 void DisposeTree(View view){foreach(var child in new List<View>(view.Children))DisposeTree(child);view.Dispose();}

 // Every focus, scroll and reorder change goes through here. A running
 // animation is stopped where it is (its values are kept) and any tile it was
 // moving is retargeted, so fast presses glide instead of snapping.
 void ApplyFocus(bool animate=true)
 {
  if(motion!=null){motion.Stop();motion.Dispose();motion=null;}
  if(tiles.Count==0)return;
  focus=Math.Clamp(focus,0,tiles.Count-1);
  var anim=animate?new Animation(MotionMs):null;
  int row=inBar?0:RowOf(focus);bool list=row>0||arranging;
  var next=new HashSet<Tile>();
  for(int i=0;i<tiles.Count;i++){
   var t=tiles[i];bool f=!inBar&&i==focus;
   float x=Margin+(i%HomeItems.Columns)*(CardW+Gap)+CardW/2f,y=RowTop(RowOf(i))+CardH/2f-(f?(holding?14:6):0);
   float scale=f?(holding?1.16f:1.1f):1,shadow=f?1:0,label=f?1:list?.62f:0,face=arranging&&!f?.5f:1;
   bool changed=x!=t.X||y!=t.Y||scale!=t.Scale||shadow!=t.ShadowOpacity||label!=t.LabelOpacity||face!=t.FaceOpacity;
   if(!changed&&!moving.Contains(t))continue;
   t.X=x;t.Y=y;t.Scale=scale;t.ShadowOpacity=shadow;t.LabelOpacity=label;t.FaceOpacity=face;
   if(anim!=null){
    next.Add(t);
    anim.AnimateTo(t.Holder,"Position",new Position(x,y,0),ease);
    anim.AnimateTo(t.Holder,"Scale",new Vector3(scale,scale,1),ease);
    anim.AnimateTo(t.Shadow,"Opacity",shadow,ease);
    anim.AnimateTo(t.Label,"Opacity",label,ease);
    anim.AnimateTo(t.Face,"Opacity",face,ease);
   }else{
    t.Holder.Position=new Position(x,y,0);t.Holder.Scale=new Vector3(scale,scale,1);
    t.Shadow.Opacity=shadow;t.Label.Opacity=label;t.Face.Opacity=face;
   }
  }
  moving=next;
  if(!inBar)tiles[focus].Holder.RaiseToTop();
  float stageY=ScrollFor(row),barOpacity=row==0&&!arranging?1:0,headerOpacity=list?1:0,dim=list?.55f:0;
  if(anim!=null){
   anim.AnimateTo(stage,"Position",new Position(0,stageY,0),ease);
   anim.AnimateTo(listDim,"Opacity",dim,ease);
   anim.AnimateTo(bar,"Opacity",barOpacity,ease);
   anim.AnimateTo(onHomeHeader,"Opacity",headerOpacity,ease);
   motion=anim;motion.Play();
  }else{
   stage.Position=new Position(0,stageY,0);listDim.Opacity=dim;bar.Opacity=barOpacity;onHomeHeader.Opacity=headerOpacity;
  }
  for(int i=0;i<2;i++){
   bool f=inBar&&pill==i;
   pills[i].BackgroundColor=f?white:new Color(1,1,1,.12f);
   pillLabels[i].TextColor=f?ink:white;
   pills[i].Scale=new Vector3(f?1.06f:1,f?1.06f:1,1);
  }
  if(arranging)notice.Text=holding?"Use the arrows to move · Select to drop":"Select an item to move it · Back when done";
  WriteState("focus");
 }

 void OnKey(object sender,Window.KeyEventArgs e)
 {
  if(e.Key==null||e.Key.State!=Key.StateType.Down)return;string k=e.Key.KeyPressedName;
  long now=Environment.TickCount64;if(k==lastKey&&now-lastKeyAt<180)return;lastKey=k;lastKeyAt=now;
  try{
   if(k=="XF86Home"){Home("home_key");return;}
   if(k=="XF86SysMenu"||k=="XF86More"){OpenSettings("settings_key");return;}
   if(settingsRoot!=null){SettingsKey(k);return;}
   bool back=k=="XF86Back"||k=="Back"||k=="Escape"||k=="XF86Exit",select=k=="Return"||k=="KP_Enter";
   if(tiles.Count==0){if(back)Launch(TvPlusApp);return;}
   if(inBar){
    if(k=="Left"||k=="Right"){pill=Math.Clamp(pill+(k=="Left"?-1:1),0,1);ApplyFocus();}
    else if(k=="Down"||back){inBar=false;ApplyFocus();}
    else if(select){if(pill==0)StartArranging();else OpenSettings("settings_pill");}
    return;
   }
   if(k=="Left"||k=="Right"||k=="Up"||k=="Down"){
    int next=HomeItems.Move(tiles.Count,focus,k);
    if(next<0){if(arranging)return;inBar=true;pill=0;}
    else if(holding){HomeItems.MoveItem(tiles,focus,next);focus=next;}
    else focus=next;
    ApplyFocus();
   }
   else if(select){if(arranging){holding=!holding;ApplyFocus();}else Activate(tiles[focus].Item);}
   else if(back){
    if(holding){holding=false;ApplyFocus();}
    else if(arranging){StopArranging();ApplyFocus();}
    else if(focus>=HomeItems.Columns){focus%=HomeItems.Columns;ApplyFocus();}
    else Launch(TvPlusApp);
   }
  }catch(Exception ex){ShowError(ex.Message);}
 }
 void StartArranging(){arranging=true;holding=false;inBar=false;focus=0;ApplyFocus();WriteState("arrange_start");}
 void StopArranging()
 {
  if(!arranging)return;
  arranging=false;holding=false;notice.Text="";
  SaveOrder();WriteState("arrange_saved");
 }
 string OrderPath(){return System.IO.Path.Combine(DirectoryInfo.Data,OrderFile);}
 List<string> LoadSavedOrder()
 {
  try{var path=OrderPath();if(File.Exists(path))return HomeItems.ParseOrder(File.ReadAllText(path));}
  catch(Exception ex){orderError=ex.Message;}
  return new List<string>();
 }
 void SaveOrder()
 {
  try{
   var path=OrderPath();var tmp=path+".tmp";
   File.WriteAllText(tmp,HomeItems.SerializeOrder(tiles.Select(t=>t.Item.Key)));File.Move(tmp,path,true);orderError="";
  }catch(Exception ex){orderError=ex.Message;ShowError("The new order could not be saved.");}
 }
 void Activate(HomeItem item)
 {
  notice.Text="";
  if(item.App!=null){Launch(item.App.Id);return;}
  if(item.Kind=="app"){
   // TV Plus tunes by number from major/minor extra data; open the app itself if refused.
   bool linked=item.Channel!=null?Launch(item.AppId,channel:item.Channel,reportFailure:false):item.Url!=""&&Launch(item.AppId,null,item.Url,false);
   if(!linked)Launch(item.AppId);
   return;
  }
  if(item.Kind=="web"){
   if(item.Url==""){ShowError("Set the "+item.Name+" website in home.local.json.");return;}
   Launch(BrowserApp,null,item.Url);return;
  }
  // Stremio's TV app never reads incoming links, so it always opens at home.
  Launch(StremioApp);
 }

 void OpenSettings(string activity)
 {
  clockTimer?.Start();StopArranging();editing="";
  if(settingsRoot==null){
   settingsRoot=new View{Size2D=new Size2D(1920,1080),BackgroundColor=new Color(.04f,.04f,.05f,.97f),Opacity=0};
   Window.Default.Add(settingsRoot);
   settingsRoot.Add(Label("Quick Settings",80,70,1200,100,72,white,"Display"));
   RefreshSettings();
   SettingsTile("Volume","volume","Select · Left / Right to adjust","volume",0,0);
   SettingsTile("Brightness","brightness","Select · Left / Right to adjust","brightness",1,0);
   SettingsTile("Game Mode","game-mode","Select to switch on or off","game",2,0);
   SettingsTile("Sleep Timer","sleeptimer","Select to change the timer","sleep",3,0);
   SettingsTile("Sound","mute","Select to mute or unmute","mute",0,1);
   SettingsTile("Controllers","controllers","DualSense · hold PS + Create","controller",1,1);
   SettingsTile("Network","network","Wi-Fi and connection setup","network",2,1);
   SettingsTile("Advanced","app:org.tizen.menu","Open Samsung's full settings","settings",3,1);
   settingsDetail=Label("",80,1000,1300,40,24,soft);settingsRoot.Add(settingsDetail);
   settingsNotice=Label("",80,960,1760,36,24,warm);settingsRoot.Add(settingsNotice);
   var hint=Label("Back to Home",1310,1000,530,40,24,soft);hint.HorizontalAlignment=HorizontalAlignment.End;settingsRoot.Add(hint);
   settingFocus=0;UpdateSettings(false);
   settingsFade=new Animation(260);settingsFade.AnimateTo(settingsRoot,"Opacity",1f,ease);settingsFade.Play();
  }else{RefreshSettings();UpdateSettings(false);}
  WriteState(activity);
 }
 void CloseSettings()
 {
  if(settingsRoot==null)return;
  if(settingsMotion!=null){settingsMotion.Stop();settingsMotion.Dispose();settingsMotion=null;}
  if(settingsFade!=null){settingsFade.Stop();settingsFade.Dispose();settingsFade=null;}
  Window.Default.Remove(settingsRoot);DisposeTree(settingsRoot);
  settingsRoot=null;settingsDetail=null;settingsNotice=null;settingSlots.Clear();editing="";
 }
 void SettingsTile(string name,string action,string description,string icon,int column,int row)
 {
  int x=80+column*450,y=262+row*332,w=410,h=286;
  var card=new View{Position=new Position(x+w/2f,y+h/2f,0),Size2D=new Size2D(w,h),CornerRadius=new Vector4(24,24,24,24),PivotPoint=new Position(.5f,.5f,.5f),PositionUsesPivotPoint=true};
  card.Add(new ImageView{ResourceUrl=Root+"quick-"+icon+".svg",Size2D=new Size2D(w,h)});
  card.Add(Label(name,26,25,348,42,29,white,"Semibold"));
  var value=Label("",26,151,358,56,38,white,"Display");card.Add(value);
  card.Add(Label(description,26,226,370,34,20,new Color(.95f,.96f,1,1)));
  settingsRoot.Add(card);
  settingSlots.Add(new SettingSlot{Card=card,Value=value,Name=name,Action=action});
 }
 void UpdateSettings(bool animate=true)
 {
  if(settingsRoot==null)return;
  if(settingsMotion!=null){settingsMotion.Stop();settingsMotion.Dispose();settingsMotion=null;}
  var anim=animate?new Animation(MotionMs):null;
  for(int i=0;i<settingSlots.Count;i++){
   var s=settingSlots[i];float scale=i==settingFocus?1.06f:1;
   s.Card.BorderlineWidth=i==settingFocus?3:0;s.Card.BorderlineColor=new Color(1,1,1,.85f);
   if(anim!=null)anim.AnimateTo(s.Card,"Scale",new Vector3(scale,scale,1),ease);else s.Card.Scale=new Vector3(scale,scale,1);
  }
  settingSlots[settingFocus].Card.RaiseToTop();
  if(anim!=null){settingsMotion=anim;anim.Play();}
  settingSlots[0].Value.Text=currentVolume<0?"Unavailable":currentVolume.ToString();
  settingSlots[1].Value.Text=SettingName("brightness");
  settingSlots[2].Value.Text=SettingName("game-mode");
  settingSlots[3].Value.Text=SettingName("sleeptimer");
  settingSlots[4].Value.Text=currentMute<0?"Unavailable":currentMute==1?"Muted":"Sound on";
  settingSlots[5].Value.Text="Pair controller";
  settingSlots[6].Value.Text="Connections";
  settingSlots[7].Value.Text="More settings";
  settingsDetail.Text=editing!=""?"Left / Right to adjust "+editing+" · Select or Back to finish":"Your everyday controls";
  WriteState("settings_focus");
 }
 void SettingsKey(string k)
 {
  bool back=k=="XF86Back"||k=="Back"||k=="Escape"||k=="XF86Exit",select=k=="Return"||k=="KP_Enter";
  if(editing!=""){
   if(k=="Left"||k=="Right"){int d=k=="Left"?-1:1;if(editing=="volume")ChangeVolume(d);else ChangeBrightness(d);}
   else if(select||back){editing="";UpdateSettings();}
   return;
  }
  if(k=="Left"||k=="Right"||k=="Up"||k=="Down"){
   int next=HomeItems.Move(settingSlots.Count,settingFocus,k,4);
   if(next>=0&&next!=settingFocus){settingFocus=next;UpdateSettings();}
  }
  else if(select){settingsNotice.Text="";ActivateSetting(settingSlots[settingFocus].Action);}
  else if(back){CloseSettings();ApplyFocus(false);WriteState("settings_back");}
 }
 void ActivateSetting(string a)
 {
  if(a.StartsWith("app:")){Launch(a.Substring(4));return;}
  if(a=="controllers"){Launch("org.tizen.menu","add-bluetooth-keyboard");return;}
  if(a=="network"){Launch("org.tizen.menu","networksettings");return;}
  if(a=="volume"||a=="brightness"){RefreshSettings();if(a=="brightness"&&!CanEdit(a)){ShowError("Brightness is unavailable for the current input.");return;}editing=a;UpdateSettings();return;}
  if(a=="game-mode"){RefreshSettings();if(SettingValues.TryToggle(SettingValue(a),out var next))SetSetting(a,next);else ShowError("Use Advanced settings for this mode.");return;}
  if(a=="sleeptimer"){RefreshSettings();try{double min,max,step;if(CSharpGetItemMinMaxStepValue(a,out min,out max,out step)&&SettingValues.TryNext(SettingValue(a),min,max,step,out var next))SetSetting(a,next);else ShowError("Use Advanced settings for the sleep timer.");}catch{ShowError("Use Advanced settings for the sleep timer.");}return;}
  if(a=="mute"){int n;int r=sound_manager_get_master_mute(out n);if(r==0)r=sound_manager_set_master_mute(n==1?0:1);if(r!=0)ShowError("Use the remote's mute button.");RefreshSettings();UpdateSettings();WriteState("mute_changed");}
 }
 void RefreshSettings(){
  currentVolume=SettingValues.ReadOrUnavailable(()=>sound_manager_get_master_volume(out var v)==0?v:-1);
  currentMute=SettingValues.ReadOrUnavailable(()=>sound_manager_get_master_mute(out var m)==0?m:-1);
  foreach(var id in new[]{"brightness","game-mode","sleeptimer"}){
   try{if(CSharpGetItemValue(id,out var name,out var value)&&!string.IsNullOrEmpty(value)){settingValues[id]=value;settingNames[id]=name;}else{settingValues.Remove(id);settingNames.Remove(id);}
    settingEnabled[id]=CSharpGetItemEnable(id,out var enabled)&&enabled;
   }catch{settingValues.Remove(id);settingNames.Remove(id);settingEnabled[id]=false;}
  }
  try{if(!CSharpGetItemMinMaxStepValue("brightness",out brightnessMin,out brightnessMax,out brightnessStep)||!SettingValues.ValidRange(brightnessMin,brightnessMax,brightnessStep))settingEnabled["brightness"]=false;}catch{settingEnabled["brightness"]=false;}
 }
 string SettingValue(string id){return settingValues.TryGetValue(id,out var v)?v:"";}
 string SettingName(string id){return settingNames.TryGetValue(id,out var v)?v:"Unavailable";}
 bool CanEdit(string id){return settingEnabled.TryGetValue(id,out var enabled)&&enabled&&settingValues.ContainsKey(id);}
 void SetSetting(string id,string value){
  if(!CanEdit(id)){ShowError("This setting is unavailable for the current input.");return;}
  bool ok=false;try{ok=CSharpSetItemValue(id,value);}catch{}
  RefreshSettings();UpdateSettings();
  bool verified=ok&&SettingValues.Equivalent(value,SettingValue(id));
  if(!verified)ShowError("The TV could not apply this setting. Try Advanced settings.");
  WriteState("setting:"+id+":"+value+":"+verified);
 }
 void ChangeBrightness(int delta){double n;if(double.TryParse(SettingValue("brightness"),NumberStyles.Float,CultureInfo.InvariantCulture,out n))SetSetting("brightness",Math.Max(brightnessMin,Math.Min(brightnessMax,n+delta*brightnessStep)).ToString(CultureInfo.InvariantCulture));}
 void ChangeVolume(int delta){int n;int r=sound_manager_get_master_volume(out n);if(r==0)r=sound_manager_set_master_volume(Math.Max(0,Math.Min(100,n+delta)));if(r!=0)ShowError("Use the remote's volume buttons.");RefreshSettings();UpdateSettings();WriteState("volume_changed");}
 bool Launch(string id,string menuItem=null,string uri=null,bool reportFailure=true,string channel=null)
 {
  IntPtr c;int r=app_control_create(out c);if(r!=0){if(reportFailure)ShowError("Could not open the app.");return false;}
  try{r=app_control_set_app_id(c,id);
   if(r==0)r=app_control_set_operation(c,uri==null?"http://tizen.org/appcontrol/operation/default":"http://tizen.org/appcontrol/operation/view");
   if(r==0&&uri!=null)r=app_control_set_uri(c,uri);
   if(r==0&&channel!=null){
    r=app_control_add_extra_data(c,"major",channel);
    if(r==0)r=app_control_add_extra_data(c,"minor","0");
   }
   if(r==0&&id=="org.tizen.menu"){
    if(menuItem!=null){
     r=app_control_add_extra_data(c,"menuitem",menuItem);
     if(r==0)r=app_control_add_extra_data(c,"launchoption","pressed");
    }
    if(r==0)r=app_control_add_extra_data(c,"__K_EX_FORCE_BOOST","enable");
    if(r==0)r=app_control_add_extra_data(c,"__K_SPLASH_SCREEN","LA_UI_VR_TRANSPARENT");
   }
   if(r==0)r=app_control_send_launch_request(c,IntPtr.Zero,IntPtr.Zero);WriteState("launch:"+id+(menuItem==null?"":":"+menuItem)+(uri==null?"":":uri")+(channel==null?"":":ch"+channel)+":"+r);
   if(r!=0&&reportFailure)ShowError("Could not open this screen. Try Advanced settings.");
   return r==0;
  }finally{app_control_destroy(c);}
 }
 // Runs on the UI thread: Tizen's synchronization context resumes the await there.
 async void RefreshWeather()
 {
  if(config.Weather==null||weatherBusy)return;weatherBusy=true;
  try{
   var now=Weather.Parse(await http.GetStringAsync(Weather.Url(config.Weather)));
   weatherIcon.ResourceUrl=Root+"weather-"+now.Icon+".svg";
   weatherText.Text=now.Temperature+"°  "+now.Condition+" · "+config.Weather.Name;
   weatherRow.Opacity=1;weatherAt=DateTime.UtcNow;weatherState=now.Temperature+":"+now.Icon;weatherError="";
  }catch(Exception ex){weatherError=ex.GetType().Name;}
  finally{weatherBusy=false;WriteState("weather");}
 }
 void ShowError(string text){try{if(settingsNotice!=null)settingsNotice.Text=text;else if(notice!=null)notice.Text=text;}catch{}WriteState("error:"+text);}
 int ArtworkReadyCount(){int n=0;foreach(var t in tiles)if(t.Art!=null&&t.Art.LoadingStatus==ImageView.LoadingStatusType.Ready)n++;return n;}
 void WriteState(string activity){try{File.WriteAllText(StateFile,DateTime.UtcNow.ToString("o")+"\nactivity="+activity+"\nkey="+lastKey+"\nstyle=quiet-dock\nfont_loaded="+fontLoaded+"\nbuild_ms="+buildMilliseconds+"\nfocus="+focus+"\nin_bar="+inBar+"\narranging="+arranging+"\nholding="+holding+"\nsettings_open="+(settingsRoot!=null)+"\nsetting_focus="+settingFocus+"\nselected_name="+(focus>=0&&focus<tiles.Count?tiles[focus].Item.Name:"")+"\ntile_count="+tiles.Count+"\nlibrary_count="+library.Count+"\nlibrary_error="+libraryError+"\nconfig_error="+configError+"\norder_error="+orderError+"\nartwork_ready="+ArtworkReadyCount()+"\nweather="+weatherState+"\nweather_error="+weatherError+"\nwallpapers="+wallpapers.Count+"\nwallpaper_index="+wallIndex+"\nprocess_id="+Process.GetCurrentProcess().Id+"\nediting="+editing+"\nvolume="+currentVolume+"\nmute="+currentMute+"\nbrightness="+SettingValue("brightness")+"\ngame-mode="+SettingValue("game-mode")+"\nsleeptimer="+SettingValue("sleeptimer")+"\n");}catch{}}
 public static void Main(string[] args){using(var app=new QuietHome())app.Run(args);}
}
