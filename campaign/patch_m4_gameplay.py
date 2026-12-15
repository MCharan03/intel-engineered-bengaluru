"""One-shot M4 patch for gameplay.py: swap the imported GLB protagonist for
the procedural Protagonist and replace the blend/pose driver with the new
articulated skeleton driver. Splices by unique text anchors so the rest of
the file is untouched."""
from pathlib import Path

path = Path(__file__).with_name("gameplay.py")
src = path.read_text(encoding="utf8")

NEW_INIT = '''        # M4: procedural municipal engineer (protagonist.py). Rigid segments
        # on a real joint chain: the arms cannot collapse, the hands are exact
        # grip frames, and forward bending is defined by this rig.
        self.player=Protagonist(self.root,"Kavya Rao - flood response engineer")
        self.hand_r=self.player.hand_r
        self.hand_l=self.player.hand_l
        self.torso_joint=self.player.torso_joint
        self.player_clips={}
        self.action_clips={}
        self._action_name=None;self._action_t=0.0;self._action_weight=0.0
        self.carry_mode="";self.interaction_pose=None
'''

start = src.index("        self.player=Person(self.root,'field engineer'")
end = src.index("        self.keys={};self.heading=0")
src = src[:start] + NEW_INIT + src[end:]

NEW_MOVE = '''    def move(self,dt):
        win=self.base.win
        if not getattr(self.base,'verify',False) and hasattr(win,'getPointer') and win.getProperties().getForeground():
            p=win.getPointer(0);cx=win.getXSize()//2;cy=win.getYSize()//2
            if p.getInWindow():
                self.heading-=(p.getX()-cx)*self.camera_sensitivity;self.pitch=max(-9,min(42,self.pitch+(p.getY()-cy)*self.camera_sensitivity*1.03))
                win.movePointer(0,cx,cy)
        self.heading+=(self.keys['arrow_left']-self.keys['arrow_right'])*dt*100
        ang=radians(self.heading);forward=Vec3(-sin(ang),cos(ang),0);right=Vec3(cos(ang),sin(ang),0)
        direction=forward*(self.keys['w']-self.keys['s'])+right*(self.keys['d']-self.keys['a'])
        if direction.lengthSquared()>0:direction.normalize()
        p=self.position
        depth=0.0
        if self.water_depth_provider:
            try:depth=max(0.0,float(self.water_depth_provider(p.x,p.y)))
            except Exception:depth=0.0
        base_speed=5.9 if self.keys['shift'] else (1.5 if self.keys['control'] else 3.15)
        # Heavy loads slow the walk and block sprinting.
        carry_factor={"pump":.62,"bag":.82,"rake":.95,"shovel":.95}.get(getattr(self,"carry_mode",""),1.0)
        if carry_factor<.7 and self.keys['shift']:
            base_speed=3.15
        base_speed*=carry_factor
        speed=capped_speed(base_speed,depth)
        # A working pose roots the engineer; movement cancels it cleanly.
        if getattr(self,"working",False) and direction.lengthSquared()>0:
            self.working=False
        if getattr(self,"working",False):
            speed=0.0
        desired=direction*speed
        has_input=direction.lengthSquared()>0
        accel=(13.0 if has_input else 18.0)*(.65 if depth>.02 else 1.0)
        nvx,nvy=approach_velocity(self.velocity.x,self.velocity.y,desired.x,desired.y,accel*dt)
        self.velocity=Vec3(nvx,nvy,self.velocity.z)
        if not has_input and self.velocity.length()<.08:self.velocity=Vec3(0,0,self.velocity.z)
        for axis in (0,1):
            proposed=Vec3(p);proposed[axis]+=self.velocity[axis]*dt
            radius=.23
            samples=max(1,int(abs(self.velocity[axis]*dt)/.16)+1)
            clear=True
            for step in range(1,samples+1):
                q=Vec3(p);q[axis]+=self.velocity[axis]*dt*step/samples
                if not all(self.world.walkable(q.x+dx,q.y+dy) for dx,dy in ((0,0),(radius,0),(-radius,0),(0,radius),(0,-radius))):
                    clear=False;break
            if clear:p=proposed
        self.vz-=9.81*dt;self.air=max(0,self.air+self.vz*dt)
        if self.air<=0:self.vz=0
        p.z=self.world.ground_z(p.x,p.y)+self.air;self.player.root.setPos(p)
        pace=self.velocity.length()
        if pace>.05:
            target=degrees(atan2(-self.velocity.x,self.velocity.y))
            self._player_heading=turn_toward_degrees(self._player_heading,target,dt)
            self.player.root.setH(self._player_heading)
        # M4: the whole body is posed by the articulated skeleton. The root
        # stays upright (no root pitch/crouch hack) so nothing can bend
        # backwards and no bend is faked by rotating the player node.
        self._base_pitch=0.0;self._work_pitch=0.0;self._crouch=0.0
        self.player.root.setP(0)
        self.phase+=dt*pace*3.1
        self.player.set_locomotion(pace)
        self.player.step(dt)
        self.player_animation=locomotion_state(pace)
        if pace>.5 and self.air<=0 and self.phase>=self.next_step:
            if 'steps' in self.sounds:self.sounds['steps'].play()
            self.next_step=self.phase+pi
        self._cam_heading=turn_toward_degrees(self._cam_heading,self.heading,dt,max_rate=720.0,rate=9.0)
        self._cam_pitch+=(self.pitch-self._cam_pitch)*(1-exp(-10*dt))
        cam_ang=radians(self._cam_heading)
        cam_forward=Vec3(-sin(cam_ang),cos(cam_ang),0);cam_right=Vec3(cos(cam_ang),sin(cam_ang),0)
        aim=p+Vec3(0,0,1.26)
        focus_distance=min(((contact.root.getPos()-p).length() for contact in self.contacts),default=99)
        target_distance=max(2.4,self.camera_distance-(.7 if focus_distance<5 else 0))
        if self.dialogue_focus is not None:
            fx,fy,fz=self.dialogue_focus
            aim=Vec3(aim.x+((p.x+fx)/2-aim.x)*.55,aim.y+((p.y+fy)/2-aim.y)*.55,1.3)
            target_distance=min(target_distance,3.4)
        self._cam_distance+=(target_distance-self._cam_distance)*(1-exp(-4*dt))
        elev=radians(self._cam_pitch)
        offset=-cam_forward*(self._cam_distance*cos(elev))+cam_right*self.shoulder+Vec3(0,0,self._cam_distance*sin(elev))
        dynamic_blocks=[]
        for car,dy,y,speed_value,*_current in self.traffic:
            position=car.getPos(self.root)
            ground=self.world.ground_z(position.x,position.y)
            radius=3.9 if speed_value<5 else 1.55
            top=2.75 if speed_value<5 else 1.85
            dynamic_blocks.append((position.x,position.y,radius,ground+.18,ground+top))
        for parked in self.parked_vehicles:
            position=parked.getPos(self.root)
            ground=self.world.ground_z(position.x,position.y)
            dynamic_blocks.append((position.x,position.y,1.4,ground+.15,ground+1.8))
        offset,distance,side=collision_aware_camera_offset(
            self.world.walkable,aim,offset,cam_right,[*self.world.camera_blocks,*dynamic_blocks])
        if distance<.48:distance=.48
        target_pos=aim+offset*distance
        target_pos.z=max(target_pos.z,self.world.ground_z(target_pos.x,target_pos.y)+.22)
        if self._cam_aim is None:self._cam_aim=Vec3(aim)
        else:self._cam_aim=self._cam_aim+(aim-self._cam_aim)*(1-exp(-12*dt))
        cam=self.base.camera
        if self.has_camera:cam.setPos(cam.getPos()+(target_pos-cam.getPos())*(1-exp(-14*dt)))
        else:cam.setPos(target_pos);self.has_camera=True
        cam.lookAt(self._cam_aim+cam_forward*1.05+cam_right*.26)

'''
start = src.index("    def move(self,dt):")
end = src.index("    def update(self,dt,active=True,storm=0.0):")
src = src[:start] + NEW_MOVE + src[end:]

OLD_POSE = '''    def set_pose_clip(self,name,weight=1.0):
        """M3.1: force an authored action clip (by short name) over blends."""
        prev=getattr(self,"_pose_clip",None)
        self._pose_clip=name
        self._pose_clip_weight=max(0.0,min(1.0,float(weight)))
        if name and name!=prev and name in getattr(self,"action_clips",{}):
            clip=self.action_clips[name]
            try:self.player_actor.loop(clip,restart=1)
            except Exception:pass
            try:self.player_actor.setControlEffect(clip,1.0)
            except Exception:pass
'''
NEW_POSE = '''    def set_action_pose(self,name,t=0.0,weight=1.0,carry=""):
        """Drive one articulated interaction pose (protagonist.action_pose).

        name=None clears it. t is progress/stroke phase. No root rotation is
        used: the skeleton bends at hips, spine and knees.
        """
        self._action_name=name;self._action_t=float(t)
        self._action_weight=max(0.0,min(1.0,float(weight)))
        if not name:
            self.player.clear_action()
            return
        self.player.set_action(action_pose(name,self._action_t,carry or self.carry_mode),
                               self._action_weight)
'''
if OLD_POSE in src:
    src = src.replace(OLD_POSE, NEW_POSE)
else:
    raise SystemExit("pose block anchor not found")

src = src.replace("from materials import apply as apply_material",
                  "from materials import apply as apply_material\nfrom protagonist import Protagonist, action_pose")

src = src.replace("        self._cam_aim=None;self._blend_weights=blend_weights(0.0)",
                  "        self._cam_aim=None")

src = src.replace("        self.player_actor.cleanup()\n", "")

path.write_text(src, encoding="utf8")
print("patched gameplay.py", len(src), "bytes")
