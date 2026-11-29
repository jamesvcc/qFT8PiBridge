// Parametric reference enclosure concept; confirm actual hardware dimensions before printing.
// qFT8 Pi Bridge — adjustable enclosure concept, not a fit-tested STL.
// Measure your actual stacked hardware and connector openings before printing.
// Units: mm. Pi Zero outline reference 65 x 30, hole pitch 58 x 23.
part="base"; // base or lid
board_x=65; board_y=30; clearance=2; wall=2; bottom=2;
stack_height=31; // measure from mounting surface to top face of TFT
post_height=4; post_d=6; screw_d=2.8; lip=1.0;
outer_x=board_x+2*(clearance+wall); outer_y=board_y+2*(clearance+wall);
outer_z=bottom+post_height+stack_height+2;
screen_x=26; screen_y=26; screen_cx=outer_x/2; screen_cy=outer_y/2;
// Default generic opening; adjust to the measured port location and height.
usb_x=outer_x*0.45; usb_width=32; usb_z=8; usb_height=8;
module posts(h){
 for(x=[-29,29],y=[-11.5,11.5]) translate([outer_x/2+x,outer_y/2+y,bottom])
 difference(){cylinder(h=h,d=post_d,$fn=32);cylinder(h=h+0.1,d=screw_d,$fn=32);}
}
module base(){
 difference(){
 union(){
 difference(){cube([outer_x,outer_y,outer_z]);translate([wall,wall,bottom])cube([outer_x-2*wall,outer_y-2*wall,outer_z]);}
 posts(post_height);
 }
 translate([usb_x-usb_width/2,-1,usb_z])cube([usb_width,wall+2,usb_height]);
 // ventilation slots in sidewall, not underneath the battery
 for(i=[1:5])translate([8+i*8,outer_y-wall-1,outer_z-12])cube([4,wall+2,6]);
 }
}
module lid(){
 difference(){
 union(){cube([outer_x,outer_y,wall]);translate([wall+0.25,wall+0.25,wall])difference(){cube([outer_x-2*wall-0.5,outer_y-2*wall-0.5,lip]);translate([lip,lip,-0.1])cube([outer_x-2*wall-0.5-2*lip,outer_y-2*wall-0.5-2*lip,lip+0.2]);}}
 translate([screen_cx-screen_x/2,screen_cy-screen_y/2,-1])cube([screen_x,screen_y,wall+lip+2]);
 // Button and mounting openings are intentionally not assumed; add from measured coordinates.
 }
}
if(part=="base")base();else lid();
