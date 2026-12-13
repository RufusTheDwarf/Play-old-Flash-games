// SPDX-License-Identifier: GPL-3.0-or-later
class ModelTests {
    static function check(ok:Bool, name:String):Void {
        if (!ok) throw name;
    }
    static function keys(...codes:Int):Map<Int,Bool> {
        var result = new Map<Int,Bool>();
        for (code in codes) result.set(code,true);
        return result;
    }
    static function neon():Void {
        var m=new NeonCircuit();
        for (stage in 1...4) {
            check(m.level==stage && !m.connected(),"neon initial scramble");
            var target=m.target.copy();
            for (i in 0...target.length) {
                var count=0;
                while (m.level==stage && m.result==0 && m.tiles[i]!=target[i] && count<4) {
                    m.turn(i); count++;
                }
            }
            check(m.level>stage || m.result==1,"neon solve "+stage);
        }
        check(m.result==1 && m.score>1500,"neon victory");
        m.reset(); m.time=1; m.tick(keys()); check(m.result==-1,"neon timeout");
    }
    static function ember():Void {
        var m=new EmberDepths();
        for (stage in 1...4) {
            check(m.level==stage,"ember stage");
            for (i in 0...4) {
                var p=m.ledges[i]; var next=m.ledges[i+1];
                var takeoff=p.x+p.w-24;
                for (_ in 0...60) {
                    if (m.x>=takeoff) break;
                    m.tick(keys(39));
                }
                check(m.grounded,"ember takeoff "+stage+"/"+i);
                m.jump();
                var goal=i==3 ? 595.0 : next.x+next.w/2;
                for (_ in 0...65) {
                    var delta=goal-m.x;
                    m.tick(delta>2.5 ? keys(39) : delta< -2.5 ? keys(37) : keys());
                    if (m.level!=stage || m.result!=0 || (m.grounded && m.y==next.y && Math.abs(delta)<8)) break;
                }
                if (i<3) check(m.grounded && m.y==next.y && m.gems[i],"ember landing/collect "+stage+"/"+i);
            }
        }
        check(m.result==1 && m.lives==3,"ember victory");
        m.reset(); m.x=160; m.y=391; m.vy=4; m.tick(keys());
        check(m.lives==2 && m.y==352,"ember lava");
        m.die(); m.die(); check(m.result==-1,"ember lives");
    }
    static function defense():Void {
        var m=new StaticDefense();
        for (i in 0...3) check(m.build(i),"defense build");
        check(!m.build(0) && !m.build(3) && m.credits==0,"defense purchase limits");
        for (stage in 1...4) {
            check(m.level==stage,"defense stage");
            for (i in 3...6) m.build(i);
            m.wave();
            for (_ in 0...2500) {
                if (!m.running || m.result!=0) break;
                for (i in 3...6) m.build(i);
                m.tick(keys());
            }
            check(m.level>stage || m.result==1,"defense wave clear "+stage);
        }
        check(m.result==1 && m.shields>0,"defense victory");
        m.reset(); m.wave();
        for (_ in 0...2000) if (m.result==0) m.tick(keys());
        check(m.result==-1,"defense reactor loss");
    }
    static function drift():Void {
        var m=new VectorDrift();
        for (_ in 0...4000) {
            if (m.result!=0) break;
            var delta=m.center(m.distance+m.speed*2)-m.x;
            m.tick(delta>3 ? keys(38,39) : delta< -3 ? keys(38,37) : keys(38));
        }
        check(m.result==1 && m.score>0,"drift all circuits");
        m.reset(); m.clock=1; m.tick(keys()); check(m.result==-1,"drift timeout");
        m.reset(); m.misses=2; m.distance=m.gate()-1; m.x=20; m.speed=3;
        m.tick(keys(38)); check(m.result==-1,"drift gate misses");
    }
    static function navigate(m:SignalLost, goal:String):Void {
        var queue:Array<{x:Int,y:Int,path:Array<Int>}>=[{x:m.x,y:m.y,path:[]}];
        var seen=new Map<String,Bool>();
        var dirs=[{x:1,y:0,key:39},{x:-1,y:0,key:37},{x:0,y:1,key:40},{x:0,y:-1,key:38}];
        while(queue.length>0) {
            var node=queue.shift();
            var id=node.x+":"+node.y;
            if (seen.exists(id)) continue;
            seen.set(id,true);
            if (m.board[node.y][node.x]==goal) {
                for (key in node.path) m.press(key);
                return;
            }
            for (d in dirs) {
                var x=node.x+d.x; var y=node.y+d.y;
                if (x<0 || x>=10 || y<0 || y>=7 || m.board[y][x]=="#" || (m.board[y][x]=="E" && !m.powered)) continue;
                var path=node.path.copy(); path.push(d.key); queue.push({x:x,y:y,path:path});
            }
        }
        throw "signal route not found: "+goal+" stage "+m.level;
    }
    static function signal():Void {
        var m=new SignalLost();
        var initial=m.steps; check(!m.move(0,-1) && m.steps==initial,"signal wall");
        for (stage in 1...4) {
            check(m.level==stage,"signal stage");
            navigate(m,"B"); navigate(m,"B");
            check(m.cells==2,"signal cells");
            navigate(m,"P"); check(m.powered,"signal panel");
            navigate(m,"E");
            check(m.level>stage || m.result==1,"signal exit "+stage);
        }
        check(m.result==1 && m.score>0,"signal victory");
        m.reset(); m.steps=1; m.move(1,0); check(m.result==-1,"signal battery");
    }
    static function orbital():Void {
        var m=new OrbitalSiege();
        for (_ in 0...6000) {
            if (m.result!=0) break;
            var target:Dynamic=null; var best=1e9;
            for (d in m.drones) {
                var r=Model.distance2(d.x,d.y,320,235);
                if (r<best) { target=d; best=r; }
            }
            if (target==null) { m.tick(keys()); continue; }
            var desired=Math.atan2(target.y-235,target.x-320);
            var delta=Math.atan2(Math.sin(desired-m.angle),Math.cos(desired-m.angle));
            m.tick(delta>0.07 ? keys(39,32) : delta< -0.07 ? keys(37,32) : keys(32));
        }
        check(m.result==1 && m.score>0,"orbital waves");
        m.reset();
        for (_ in 0...4000) if (m.result==0) m.tick(keys());
        check(m.result==-1,"orbital shield loss");
    }
    static function main():Void {
        neon(); ember(); defense(); drift(); signal(); orbital();
        Sys.println("Six model campaigns solved; failure, scoring and collision checks passed.");
    }
}
