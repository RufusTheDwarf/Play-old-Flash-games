// SPDX-License-Identifier: GPL-3.0-or-later
typedef Turret = {x:Float, y:Float, cooldown:Int, built:Bool};
typedef Invader = {x:Float, hp:Int};
class StaticDefense extends Model {
    public var towers:Array<Turret> = [];
    public var enemies:Array<Invader> = [];
    public var credits:Int = 0;
    public var shields:Int = 0;
    public var remaining:Int = 0;
    public var spawnClock:Int = 0;
    public var running:Bool = false;
    public var selected:Int = 0;
    public function new() {
        super("static-defense","Static Defense",0x1A2927,0xB6DD73,
            ["Build pulse turrets on numbered foundations.",
             "Click a foundation or press 1-6. Each costs 45.",
             "Space sends the next wave. Kills earn credits.", "Survive three waves with your reactor intact."]);
        reset();
    }
    #if flash
    public static function main():Void Shell.boot(new StaticDefense());
    #end
    override public function reset():Void {
        super.reset();
        towers = [for (i in 0...6) {x:100+(i%3)*210.0,y:i<3 ? 155.0 : 300.0,cooldown:0,built:false}];
        enemies = []; credits = 135; shields = 5; running = false; remaining = 0; spawnClock = 0; selected = 0;
    }
    public function build(i:Int):Bool {
        if (result != 0 || i<0 || i>=towers.length || towers[i].built || credits<45) return false;
        towers[i].built = true; credits -= 45; selected=i; return true;
    }
    public function wave():Void {
        if (!running && result==0) { running=true; remaining=5+level*3; spawnClock=0; }
    }
    override public function press(key:Int):Void {
        if (key>=49 && key<=54) build(key-49);
        if (key==32) wave();
    }
    override public function click(x:Float,y:Float):Void {
        for (i in 0...towers.length) if (Model.distance2(x,y,towers[i].x,towers[i].y)<30*30) build(i);
    }
    override public function tick(keys:Map<Int,Bool>):Void {
        if (result!=0 || !running) return;
        if (remaining>0 && --spawnClock<=0) {
            enemies.push({x:-12.0,hp:5+level*3}); remaining--; spawnClock=48-level*7;
        }
        for (e in enemies) e.x += 1.25+level*0.25;
        for (t in towers) if (t.built) {
            if (t.cooldown>0) t.cooldown--;
            if (t.cooldown==0) {
                var target:Null<Invader> = null;
                for (e in enemies) if (e.hp>0 && Model.distance2(e.x,225,t.x,t.y)<130*130 && (target==null || e.x>target.x)) target=e;
                if (target!=null) { target.hp-=3; t.cooldown=12; }
            }
        }
        var survivors:Array<Invader> = [];
        for (e in enemies) {
            if (e.hp<=0) { score+=50; credits+=15; }
            else if (e.x>=610) shields--;
            else survivors.push(e);
        }
        enemies=survivors;
        if (shields<=0) { result=-1; return; }
        if (remaining==0 && enemies.length==0) {
            running=false; score+=200;
            if (level==3) { score+=shields*100; result=1; }
            else { level++; credits+=35; }
        }
    }
    #if flash
    override public function draw(c:Canvas):Void {
        c.box(0,202,640,46,0x394A43);
        for (i in 0...20) c.box(i*34,224,17,2,0x829177);
        c.box(610,184,30,84,0x668B67);
        for (i in 0...towers.length) {
            var t=towers[i];
            c.disk(t.x,t.y,25,t.built ? 0x71906D : 0x344C46);
            c.disk(t.x,t.y,15,t.built ? accent : 0x1A2927);
            if (t.built) {
                c.line(t.x,t.y,t.x, t.y<225 ? t.y+24 : t.y-24,0xE1E8BF,7);
                if (t.cooldown>=10) {
                    for (e in enemies) if (Model.distance2(e.x,225,t.x,t.y)<130*130) {
                        c.line(t.x,t.y,e.x,225,accent,2); break;
                    }
                }
            } else c.label(t.x-6,t.y-12,Std.string(i+1),17,accent,true);
        }
        for (e in enemies) {
            c.box(e.x-10,215,20,20,0xD27150);
            c.box(e.x-12,207,24,3,0x4A302D);
            c.box(e.x-12,207,24*e.hp/(5+level*3),3,accent);
        }
        c.label(20,65,"CREDITS " + credits + "    SHIELD " + shields + "    INCOMING " + (remaining+enemies.length),17,accent,true);
        c.label(20,376,running ? "WAVE ACTIVE / build additional turrets" : "BUILD / 45 credits each     SPACE / launch wave",17);
    }
    #end
}
