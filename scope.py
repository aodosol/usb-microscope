#!/usr/bin/python3
from pathlib import Path
import math,datetime,gi,cairo
gi.require_foreign('cairo')
gi.require_version('Gtk','3.0')
gi.require_version('Gst','1.0')
from gi.repository import Gtk,Gdk,Gst,GLib
Gst.init(None)
folder=Path(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or Path.home()/'Pictures')/'顯微鏡'
def find_device(root=Path('/sys/class/video4linux')):
    for node in sorted(root.glob('video[0-9]*')):
        try:
            usb=(node/'device').resolve().parent
            if ((node/'index').read_text().strip()=='0'
                and (usb/'idVendor').read_text().strip()=='05e3'
                and (usb/'idProduct').read_text().strip()=='f12a'):
                return '/dev/'+node.name
        except OSError:
            continue
    return None

class Scope(Gtk.Window):
 def __init__(self,test=False):
    super().__init__(title='微觀  ·  USB 顯微鏡')
    self.set_default_size(980,720)
    self.test=test
    self.pipe=self.frame=self.mm=None
    self.points=[]
    self.pan=[320,240]
    self.drag=None
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    self.add(box)
    def row():
        r=Gtk.Box(spacing=8,border_width=8)
        box.pack_start(r,False,False,0)
        return r
    def btn(name,fn,toggle=False):
        b=(Gtk.ToggleButton if toggle else Gtk.Button)(label=name)
        b.connect('clicked',lambda b:fn())
        bar.add(b)
        return b
    bar=row()
    self.power=btn('開啟相機',self.toggle_camera)
    self.freeze=btn('凍結畫面',lambda:None,True)
    self.cross=btn('十字準星',self.refresh,True)
    self.zoom=Gtk.ComboBoxText()
    for i in [1,2,3,4,6,8]: self.zoom.append(str(i),f'{i}×')
    self.zoom.set_active(0)
    self.zoom.connect('changed',lambda *_:self.refresh())
    bar.add(self.zoom)
    btn('置中',self.center)
    btn('開啟相簿',self.album)
    self.photo=btn('拍照存檔',self.save)
    self.photo.get_style_context().add_class('suggested-action')
    a=self.a=Gtk.DrawingArea()
    box.pack_start(a,True,True,0)
    a.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK|Gdk.EventMask.BUTTON_MOTION_MASK)
    a.connect('draw',self.draw)
    for s in ['button-press-event','button-release-event','motion-notify-event']: a.connect(s,self.mouse)
    bar=row()
    bar.add(Gtk.Label(label='已知長度（mm）'))
    self.length=Gtk.SpinButton.new_with_range(.001,10000,.001)
    self.length.set_value(1)
    bar.add(self.length)
    btn('用兩點校正',self.calibrate)
    btn('清除兩點',self.clear)
    btn('取消校正',self.reset)
    self.result=Gtk.Label()
    bar.add(self.result)
    self.msg=Gtk.Label(xalign=0)
    self.msg.set_line_wrap(True)
    row().add(self.msg)
    self.connect('destroy',self.close)
    self.show_all()
    self.start()
    GLib.timeout_add(40,self.tick)
 def close(self,*_):
    self.stop()
    Gtk.main_quit()
 def stop(self):
    if self.pipe: self.pipe.set_state(Gst.State.NULL)
    self.pipe=self.sink=None
 def toggle_camera(self):
    if self.pipe is None:
        self.start()
    else:
        self.offline('相機已關閉，USB 仍供電。若 LED 仍亮，請使用顯微鏡的實體調光開關。')
 def offline(self,message):
    self.stop()
    self.frame=self.drag=None
    self.freeze.set_active(False)
    self.freeze.set_sensitive(False)
    self.photo.set_sensitive(False)
    self.power.set_label('開啟相機')
    self.reset()
    self.msg.set_text(message)
 def start(self):
    self.offline('正在連線…')
    self.power.set_label('關閉相機')
    dev=find_device()
    if not self.test and not dev:
        self.offline('找不到顯微鏡，請插入 USB 後按「開啟相機」。')
        return
    src='videotestsrc is-live=true' if self.test else f'v4l2src device={dev} ! video/x-raw,format=YUY2'
    self.pipe=Gst.parse_launch(src+' ! videoconvert ! video/x-raw,format=BGRx,width=640,height=480 ! appsink name=sink max-buffers=1 drop=true sync=false')
    self.sink=self.pipe.get_by_name('sink')
    self.pipe.set_state(Gst.State.PLAYING)
    self.msg.set_text('正在連線…')
 def tick(self):
    if not self.pipe:return True
    err=self.pipe.get_bus().timed_pop_filtered(0,Gst.MessageType.ERROR|Gst.MessageType.EOS)
    if err:
        self.offline('無法取得影像。請檢查 USB、關閉其他相機程式，並登入本機桌面後按「開啟相機」。')
        return True
    sample=self.sink.emit('try-pull-sample',0)
    if sample and not self.freeze.get_active():
        if self.frame is None:
            self.freeze.set_sensitive(True)
            self.photo.set_sensitive(True)
            self.msg.set_text('左鍵點兩端測距，右鍵拖曳移動畫面。改變鏡頭倍率或工作距離後請重新校正。')
        self.frame=cairo.ImageSurface.create_for_data(bytearray(sample.get_buffer().extract_dup(0,640*480*4)),cairo.FORMAT_RGB24,640,480)
        self.refresh()
    return True
 def center(self):
    self.pan=[320,240]
    self.refresh()
 def clear(self):
    self.points=[]
    self.refresh()
 def reset(self):
    self.mm=None
    self.clear()
 def calibrate(self):
    if len(self.points)!=2 or math.dist(*self.points)<1:
        self.msg.set_text('請先在刻度尺上點選兩端，再輸入實際長度。')
        return
    self.length.update()
    self.mm=self.length.get_value()/math.dist(*self.points)
    self.clear()
    self.msg.set_text('已校正。點選待測物的兩端即可測距。更動鏡頭或工作距離後請重新校正。')
 def refresh(self):
    t='已校正' if self.mm else '未校正'
    if len(self.points)==2:
        d=math.dist(*self.points)
        t=f'{d*self.mm:.3f} mm' if self.mm else f'{d:.1f} px'
    self.result.set_text(t)
    self.a.queue_draw()
 def geometry(self):
    w,h=self.a.get_allocated_width(),self.a.get_allocated_height()
    z=int(self.zoom.get_active_id())
    for i,n in enumerate([640,480]):
        m=n/(2*z)
        self.pan[i]=max(m,min(n-m,self.pan[i]))
    s=min(w/640,h/480)
    return w,h,s,z
 def mouse(self,a,e):
    w,h,s,z=self.geometry()
    if e.type==Gdk.EventType.BUTTON_RELEASE:self.drag=None
    elif e.type==Gdk.EventType.MOTION_NOTIFY:
        if self.drag:
            x,y,u,v=self.drag
            self.pan=[u+(x-e.x)/(s*z),v+(y-e.y)/(s*z)]
            self.refresh()
    elif e.button==3:self.drag=(e.x,e.y,*self.pan)
    elif e.button==1 and self.frame and abs(e.x-w/2)<=320*s and abs(e.y-h/2)<=240*s:
        if len(self.points)==2:self.points=[]
        self.points.append((self.pan[0]+(e.x-w/2)/(s*z),self.pan[1]+(e.y-h/2)/(s*z)))
        self.refresh()
 def draw(self,a,c):
    w,h,s,z=self.geometry()
    c.set_source_rgb(.04,.07,.1);c.paint()
    c.translate(w/2,h/2);c.scale(s,s)
    self.paint(c,z)
 def paint(self,c,z):
    if not self.frame:return
    c.rectangle(-320,-240,640,480);c.clip()
    c.save();c.scale(z,z);c.set_source_surface(self.frame,-self.pan[0],-self.pan[1]);c.paint();c.restore()
    c.set_source_rgb(0,1,.85);c.set_line_width(1)
    if self.cross.get_active():
        c.move_to(-320,0);c.line_to(320,0);c.move_to(0,-240);c.line_to(0,240);c.stroke()
    c.set_source_rgb(1,.65,0);c.set_line_width(2)
    p=[((x-self.pan[0])*z,(y-self.pan[1])*z) for x,y in self.points]
    for x,y in p:c.arc(x,y,4,0,math.tau);c.fill()
    if len(p)==2:c.move_to(*p[0]);c.line_to(*p[1]);c.stroke()
    if self.mm or len(p)==2:
        c.set_source_rgba(0,0,0,.78);c.rectangle(-310,187,345,43);c.fill()
        c.set_source_rgb(1,1,1);c.set_font_size(15)
        if self.mm:
            r=100*self.mm/z
            base=10**math.floor(math.log10(r))
            n=max(k*base for k in [1,2,5] if k*base<=r)
            c.rectangle(-298,216,n*z/self.mm,3);c.fill()
            c.move_to(-298,209);c.show_text(f'{n:g} mm')
        if len(p)==2:
            c.move_to(-155,212);c.show_text(self.result.get_text())
 def album(self):
    try:
        folder.mkdir(parents=True,exist_ok=True)
        Gtk.show_uri_on_window(self,folder.as_uri(),0)
    except (OSError,GLib.Error) as e:self.msg.set_text(str(e))
 def save(self):
    if not self.frame:
        self.msg.set_text('尚未取得影像，請重新連線。');return
    try:
        folder.mkdir(parents=True,exist_ok=True)
        name=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        self.frame.write_to_png(str(folder/(name+'-原圖.png')))
        out=cairo.ImageSurface(cairo.FORMAT_RGB24,640,480)
        c=cairo.Context(out);c.translate(320,240);self.paint(c,self.geometry()[3])
        out.write_to_png(str(folder/(name+'-標記.png')))
        self.msg.set_text(f'已儲存原圖與標記圖至 {folder}')
    except (OSError,cairo.Error) as e:self.msg.set_text(str(e))
if __name__=='__main__':
 Scope()
 Gtk.main()
