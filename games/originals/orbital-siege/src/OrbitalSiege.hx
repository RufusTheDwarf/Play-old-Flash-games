// SPDX-License-Identifier: GPL-3.0-or-later
typedef Shot = {x:Float,y:Float,vx:Float,vy:Float};
typedef Drone = {x:Float,y:Float,hp:Int};
class OrbitalSiege extends Model {
    public var angle:Float = -Math.PI/2;
    public var shots:Array<Shot> = [];
    public var drones:Array<Drone> = [];
    public var shields:Int = 5;
    public var remaining:Int = 0;
    public var spawnClock:Int = 0;
    public var cooldown:Int = 0;
    public var serial:Int = 0;
    public function new() {
        super("orbital-siege","Orbital Siege",0x151B36,0xF3A2C8,
            ["Defend the station from three incoming formations.",
             "Left / Right rotates the turret. Hold Space to fire.",
             "Aim ahead of approaching drones. Shield has five hits.", "P or Esc pauses the defense."]);
        reset();
    }
    #if flash
    public static function main():Void Shell.boot(new OrbitalSiege());
    #end
    override public function reset():Void {
        super.reset(); angle=-Math.PI/2; shots=[]; drones=[]; shields=5; serial=0; cooldown=0; setup();
    }
    function setup():Void { remaining=5+level*3; spawnClock=45; }
    public function fire():Void {
        if (cooldown>0 || result!=0) return;
        var dx=Math.cos(angle); var dy=Math.sin(angle);
        shots.push({x:320+dx*34,y:235+dy*34,vx:dx*8.5,vy:dy*8.5}); cooldown=6;
    }
    public function spawn():Void {
        var a=-Math.PI/2+serial++*2.399963;
        drones.push({x:320+Math.cos(a)*165,y:235+Math.sin(a)*165,hp:level==3 ? 2 : 1});
    }
    override public function tick(keys:Map<Int,Bool>):Void {
        if (result!=0) return;
        if (Model.held(keys,37)) angle-=0.10;
        if (Model.held(keys,39)) angle+=0.10;
        if (cooldown>0) cooldown--;
        if (Model.held(keys,32)) fire();
        if (remaining>0 && --spawnClock<=0) { spawn(); remaining--; spawnClock=75-level*12; }
        var bullets:Array<Shot> = [];
        for (s in shots) {
            s.x+=s.vx; s.y+=s.vy;
            var hit=false;
            for (d in drones) if (d.hp>0 && Model.distance2(s.x,s.y,d.x,d.y)<15*15) {
                d.hp--; hit=true; break;
            }
            if (!hit && s.x>=0 && s.x<640 && s.y>=50 && s.y<420) bullets.push(s);
        }
        shots=bullets;
        var survivors:Array<Drone>=[];
        for (d in drones) {
            if (d.hp<=0) { score+=100; continue; }
            var dx=320-d.x; var dy=235-d.y; var r=Math.sqrt(dx*dx+dy*dy);
            if (r<34) { shields--; continue; }
            var speed=0.65+level*0.2;
            d.x+=dx/r*speed; d.y+=dy/r*speed; survivors.push(d);
        }
        drones=survivors;
        if (shields<=0) { result=-1; return; }
        if (remaining==0 && drones.length==0) {
            score+=200;
            if (level==3) { score+=shields*100; result=1; }
            else { level++; setup(); }
        }
    }
    #if flash
    override public function draw(c:Canvas):Void {
        for (i in 0...45) c.disk((i*137+29)%640,56+(i*73)%360,1+(i%3==0 ? 1 : 0),0x546288);
        c.disk(320,235,38,0x526783);
        c.disk(320,235,28,0x90AEC5);
        c.disk(320,235,15,0x29364F);
        c.line(320,235,320+Math.cos(angle)*42,235+Math.sin(angle)*42,accent,9);
        for (d in drones) {
            c.disk(d.x,d.y,12,0xD26472);
            c.disk(d.x,d.y,6,d.hp==2 ? 0xF9DB83 : 0x633754);
        }
        for (s in shots) c.disk(s.x,s.y,4,0xFFE6A6);
        c.label(14,60,"SHIELD " + shields + "    INCOMING " + (remaining+drones.length),17,accent,true);
        c.label(14,385,"ROTATE / ARROWS     FIRE / SPACE",16);
    }
    #end
}
