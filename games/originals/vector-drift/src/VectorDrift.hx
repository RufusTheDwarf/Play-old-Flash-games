// SPDX-License-Identifier: GPL-3.0-or-later
class VectorDrift extends Model {
    public var x:Float = 320;
    public var distance:Float = 0;
    public var speed:Float = 0;
    public var clock:Int = 0;
    public var checkpoint:Int = 0;
    public var misses:Int = 0;
    public var length:Float = 0;
    public function new() {
        super("vector-drift","Vector Drift",0x172632,0x71CFEA,
            ["Race three winding circuits against the clock.",
             "Up accelerates, Down brakes. Left / Right steers.",
             "Pass the marked gates on the road. Avoid shoulders.", "Three missed gates end the run. P or Esc pauses."]);
        reset();
    }
    #if flash
    public static function main():Void Shell.boot(new VectorDrift());
    #end
    override public function reset():Void { super.reset(); setup(); }
    function setup():Void {
        distance=0; speed=0; clock=(37-level*2)*30; checkpoint=1; misses=0;
        length=1800+level*450; x=center(0);
    }
    public function center(at:Float):Float {
        return 320+Math.sin(at/(240-level*22))* (60+level*21)+Math.sin(at/1000)*25;
    }
    public function halfWidth():Float return 108-level*10;
    public function gate():Float return checkpoint*300.0;
    override public function tick(keys:Map<Int,Bool>):Void {
        if (result!=0) return;
        if (--clock<=0) { result=-1; return; }
        speed=Model.clamp(speed+(Model.held(keys,38) ? 0.18 : -0.045)-(Model.held(keys,40) ? 0.25 : 0),0,8.8);
        var steer=(Model.held(keys,39) ? 1 : 0)-(Model.held(keys,37) ? 1 : 0);
        x=Model.clamp(x+steer*(1.9+speed*0.29),20,620);
        if (Math.abs(x-center(distance))>halfWidth()-11) speed=Math.min(speed,3.1);
        distance+=speed;
        while (gate()<=length && distance>=gate()) {
            if (Math.abs(x-center(gate()))<=halfWidth()-14) score+=100;
            else misses++;
            checkpoint++;
        }
        if (misses>=3) { result=-1; return; }
        if (distance>=length) {
            score+=Std.int(clock/30)*10;
            if (level==3) result=1;
            else { level++; setup(); }
        }
    }
    #if flash
    override public function draw(c:Canvas):Void {
        for (i in 0...42) {
            var y=60+i*8;
            var at=distance+(342-y)*1.7;
            var mid=center(at);
            var w=halfWidth();
            c.box(0,y,640,8,i%2==0 ? 0x223B42 : 0x20363E);
            c.box(mid-w-5,y,2*w+10,8,0xD9D8BE);
            c.box(mid-w,y,2*w,8,0x394652);
            if (Std.int(at/25)%2==0) c.box(mid-2,y,4,8,0x8C9B9D);
            if (gate()<=length && Math.abs(at-gate())<8) c.box(mid-w,y,2*w,8,accent);
        }
        c.box(x-11,324,22,35,0x10151D);
        c.box(x-8,320,16,39,0xE9A858);
        c.box(x-6,329,12,10,0x335566);
        c.label(15,60,"TIME " + Std.int(Math.ceil(clock/30)) + "   MISSED " + misses + "/3",16,accent,true);
        c.box(12,401,616,5,0x40515B);
        c.box(12,401,616*Model.clamp(distance/length,0,1),5,accent);
        c.label(14,375,"SPEED " + Std.int(speed*20) + "    GATE " + checkpoint,16);
    }
    #end
}
