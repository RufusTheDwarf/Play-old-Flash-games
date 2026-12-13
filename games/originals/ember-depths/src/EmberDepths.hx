// SPDX-License-Identifier: GPL-3.0-or-later
typedef Ledge = {x:Float, y:Float, w:Float};
class EmberDepths extends Model {
    public var x:Float = 0;
    public var y:Float = 0; // bottom of explorer
    public var vy:Float = 0;
    public var grounded:Bool = false;
    public var lives:Int = 3;
    public var ledges:Array<Ledge> = [];
    public var gems:Array<Bool> = [];
    public var invulnerable:Int = 0;
    public function new() {
        super("ember-depths", "Ember Depths", 0x231A25, 0xFFB45B,
            ["Cross three lava chambers and collect every ember.",
             "Left / Right moves. Up or Space jumps from ledges.",
             "Reach the far-right lift after collecting all embers.", "Three lives. P or Esc pauses."]);
        reset();
    }
    #if flash
    public static function main():Void Shell.boot(new EmberDepths());
    #end
    override public function reset():Void { super.reset(); lives = 3; setup(); }
    public function setup():Void {
        ledges = [
            {x:20,y:352,w:125},
            {x:175+level*7,y:318-level*6,w:90-level*5},
            {x:310,y:266-level*5,w:85-level*5},
            {x:440,y:310-level*7,w:76-level*4},
            {x:553,y:260-level*5,w:67}
        ];
        gems = [false,false,false];
        spawn();
    }
    function spawn():Void {
        x = 65; y = 352; vy = 0; grounded = true; invulnerable = 20;
    }
    public function jump():Void {
        if (grounded && result == 0) { vy = -11.8; grounded = false; }
    }
    override public function press(key:Int):Void if (key == 38 || key == 32) jump();
    public function die():Void {
        lives--;
        if (lives <= 0) result = -1; else spawn();
    }
    override public function tick(keys:Map<Int,Bool>):Void {
        if (result != 0) return;
        if (invulnerable > 0) invulnerable--;
        if (Model.held(keys,37)) x -= 4.8;
        if (Model.held(keys,39)) x += 4.8;
        x = Model.clamp(x, 9, 631);
        var old = y;
        vy = Math.min(vy+0.62, 12);
        y += vy;
        grounded = false;
        for (p in ledges) if (vy >= 0 && old <= p.y && y >= p.y && x+8 > p.x && x-8 < p.x+p.w) {
            y = p.y; vy = 0; grounded = true; break;
        }
        if (y >= 392) { die(); return; }
        for (i in 0...3) {
            var p = ledges[i+1];
            if (!gems[i] && Model.distance2(x,y-13,p.x+p.w/2,p.y-18) < 24*24) {
                gems[i] = true; score += 100;
            }
        }
        if (grounded && x > 580 && y == ledges[4].y && gems.indexOf(false) < 0) {
            score += 250;
            if (level == 3) { score += lives*100; result = 1; }
            else { level++; setup(); }
        }
    }
    #if flash
    override public function draw(c:Canvas):Void {
        for (i in 0...12) {
            var a = i*56;
            c.line(a,51,a+28,84+(i*13)%50,0x4A2B35,5);
            c.line(a+28,84+(i*13)%50,a+56,51,0x4A2B35,5);
        }
        c.box(0,390,640,30,0x9E3729);
        for (i in 0...16) c.disk(i*43,390+(i%3)*3,12,0xF2643B);
        for (p in ledges) {
            c.box(p.x,p.y,p.w,13,0x59404C);
            c.box(p.x,p.y,p.w,4,0xB57958);
        }
        for (i in 0...3) if (!gems[i]) {
            var p = ledges[i+1];
            c.disk(p.x+p.w/2,p.y-18,8,0xFFB45B);
            c.disk(p.x+p.w/2-2,p.y-20,3,0xFFF1A5);
        }
        c.box(578,ledges[4].y-42,30,42,gems.indexOf(false)<0 ? 0x56C6A9 : 0x654F50);
        c.box(x-8,y-25,16,25,0xE9DFCA);
        c.box(x-9,y-29,18,9,0xFFB45B);
        c.box(x+1,y-23,6,5,0x283142);
        c.label(20,57,"LIVES " + lives + "    EMBERS " + (3 - [for (v in gems) if (!v) v].length) + "/3",16,accent,true);
    }
    #end
}
