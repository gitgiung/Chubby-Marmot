Add-Type -AssemblyName System.Drawing
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
New-Item -Type Directory -Force Award | Out-Null
Add-Type -ReferencedAssemblies @('System.Drawing.Common','System.Drawing.Primitives','System.ComponentModel.Primitives','System.Private.Windows.Core','System.Private.Windows.GdiPlus') -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
public class MarmotAward {
 static Bitmap img; static Graphics g;
 static Color C(string col){return ColorTranslator.FromHtml("#"+col);}
 static SolidBrush B(string col){return new SolidBrush(C(col));}
 static void Begin(int w,int h){img=new Bitmap(w*3,h*3);g=Graphics.FromImage(img);g.SmoothingMode=SmoothingMode.AntiAlias;g.ScaleTransform(3,3);g.TranslateTransform(w/2,h/2);}
 static void Save(string name){img.Save("Award/"+name+".png",System.Drawing.Imaging.ImageFormat.Png);g.Dispose();img.Dispose();}
 static void Circle(string col,float x,float y,float r){g.FillEllipse(B(col),x-r,y-r,2*r,2*r);}
 static void Line(string col,float w,params int[] xy){var pen=new Pen(C(col),w){StartCap=LineCap.Round,EndCap=LineCap.Round,LineJoin=LineJoin.Round};g.DrawLines(pen,Pts(xy));}
 static Point[] Pts(int[] xy){var pts=new Point[xy.Length/2];for(int i=0;i<pts.Length;i++)pts[i]=new Point(xy[2*i],xy[2*i+1]);return pts;}
 static void Poly(string col,params int[] xy){g.FillPolygon(B(col),Pts(xy));}
 static void Text(string text,int size,int y,bool title){
 var p=new GraphicsPath();var font=new FontFamily("휴먼둥근헤드라인");
 p.AddString(text,font,(int)FontStyle.Regular,size,new PointF(),StringFormat.GenericTypographic);
 var r=p.GetBounds();var mat=new Matrix();mat.Translate(-r.X-r.Width/2,y-r.Y-r.Height/2);p.Transform(mat);
 if(title){
 var down=new Matrix();down.Translate(0,4);p.Transform(down);
 g.DrawPath(new Pen(C("391d17"),10){LineJoin=LineJoin.Round},p);
 down.Invert();p.Transform(down);
 g.DrawPath(new Pen(C("542618"),10){LineJoin=LineJoin.Round},p);
 g.DrawPath(new Pen(C("ffdb78"),3){LineJoin=LineJoin.Round},p);
 g.FillPath(new LinearGradientBrush(new Point(0,-23),new Point(0,25),C("fffde0"),C("ffbc36")),p);
 }else g.FillPath(B("fff6cf"),p);
 }
 public static void Build(){
 Begin(420,100);Text("마멋 박치기",57,-3,true);Save("Title");
 Begin(300,72);
 foreach(int i in new[]{-1,1}){
 g.ScaleTransform(i,1);
 Poly("572516",83,-13,137,-13,126,3,137,21,92,21,83,11);
 Poly("aa3725",87,-10,131,-10,121,3,131,18,94,18,86,9);
 g.ScaleTransform(i,1);
 }
 g.FillRectangle(B("58251b"),-105,-23,210,44);
 g.FillRectangle(B("ffcc65"),-102,-20,204,38);
 g.FillRectangle(B("b93e25"),-100,-18,200,34);
 Text("새로운 능력 습득",19,-1,false);
 foreach(int x in new[]{-90,90})Poly("ffda7b",x,-6,x+4,-1,x,4,x-4,-1);
 Save("Ribbon");
 Begin(156,156);
 Circle("4c281a",0,3,65);Circle("ffefab",0,0,63);Circle("d68725",0,2,61);
 Circle("ffcf51",0,0,58);Circle("803a1b",0,0,54);Circle("244c52",0,0,51);
 for(int i=0;i<20;i++){g.RotateTransform(18);Poly("316464",0,0,-4,-50,4,-50);}
 Line("fff6b7",3,-46,-35,-39,-43,-29,-50);
 Line("ffe498",3,-45,-7,-26,-10);Line("ffcc56",3,-41,5,-24,2);Line("ffdc81",2,-39,15,-24,12);
 // Marmot dipping its forehead into a flash
 var head=new GraphicsPath();head.AddBezier(-35,23,-32,6,-27,-30,3,-29);
 head.AddBezier(3,-29,25,-31,28,-11,28,0);head.AddBezier(28,0,38,8,38,20,23,23);
 head.AddBezier(23,23,14,38,-23,42,-35,23);head.CloseFigure();
 g.DrawPath(new Pen(C("341e19"),7){LineJoin=LineJoin.Round},head);g.FillPath(B("995329"),head);
 Circle("472517",-18,-22,11);Circle("d99149",-18,-22,8);Circle("743720",-18,-22,5);
 g.FillEllipse(B("e79338"),-27,-14,53,46);g.FillEllipse(B("ffd078"),-17,1,46,29);
 Line("40231a",4,-4,-11,9,-4);Circle("331d17",4,-1,3.6f);Circle("fff9d3",4,-2,1);
 Poly("fff4cd",18,17,26,16,25,24,19,25);Line("48271a",2,13,17,20,19,26,16);
 g.FillEllipse(B("36201c"),22,5,12,9);
 Poly("ffad20",22,-19,21,-41,31,-28,43,-47,40,-27,58,-24,42,-15,48,-4,29,-10);
 Poly("fff9c7",25,-18,26,-30,32,-23,39,-35,36,-23,49,-22,37,-16,41,-10,30,-14);
 Save("Badge");
 Begin(48,48);Poly("ffdf6c",0,-23,5,-5,18,0,5,5,0,23,-5,5,-18,0,-5,-5);
 Poly("fffde2",0,-15,3,-3,12,0,3,3,0,15,-3,3,-12,0,-3,-3);Save("Star");
 Begin(800,800);
 for(int i=0;i<28;i++){g.RotateTransform(360f/28);int h=i%2==0?270:360;
 var brush=new LinearGradientBrush(new Point(0,0),new Point(0,-h-3),Color.FromArgb(150,255,201,58),Color.FromArgb(0,255,190,54));
 g.FillPolygon(brush,Pts(new int[]{0,0,-18,-h,18,-h}));}
 Save("Rays");
 Begin(768,432);
 g.Clear(Color.FromArgb(79,25,14,13));Save("Shade");
 Begin(320,320);
 for(int i=148;i>0;i--)g.FillEllipse(new SolidBrush(Color.FromArgb(3,255,192,48)),-i,-i,2*i,2*i);
 Save("Glow");
 }
}
'@
[Environment]::CurrentDirectory=$PSScriptRoot
[MarmotAward]::Build()
Pop-Location


