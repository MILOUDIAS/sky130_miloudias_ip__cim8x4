v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {Transmission gate (tg)} -260 -190 0 0 0.5 0.5 {}
C {devices/ipin.sym} -200 -80 0 0 {name=p1 lab=en}
C {devices/ipin.sym} -200 -40 0 0 {name=p2 lab=enb}
C {devices/iopin.sym} -200 0 0 0 {name=p3 lab=a}
C {devices/iopin.sym} -200 40 0 0 {name=p4 lab=b}
C {devices/iopin.sym} -200 80 0 0 {name=p5 lab=vp}
C {devices/iopin.sym} -200 120 0 0 {name=p6 lab=vn}
C {sky130_fd_pr/nfet_01v8.sym} 100 100 0 1 {name=M1n L=0.5 W=0.55 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/pfet_01v8.sym} 340 100 0 0 {name=M1p L=0.5 W=1 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 80 70 80 40 {}
N 80 40 360 40 {}
N 360 40 360 70 {}
N 80 130 80 160 {}
N 80 160 360 160 {}
N 360 160 360 130 {}
N 220 40 220 20 {}
C {devices/lab_pin.sym} 220 20 1 0 {name=l7 sig_type=std_logic lab=a}
N 220 160 220 180 {}
C {devices/lab_pin.sym} 220 180 3 0 {name=l8 sig_type=std_logic lab=b}
N 120 100 140 100 {}
C {devices/lab_pin.sym} 140 100 0 1 {name=l9 sig_type=std_logic lab=en}
N 320 100 300 100 {}
C {devices/lab_pin.sym} 300 100 0 0 {name=l10 sig_type=std_logic lab=enb}
N 80 100 20 100 {}
C {devices/lab_pin.sym} 20 100 0 0 {name=l11 sig_type=std_logic lab=vn}
N 360 100 420 100 {}
C {devices/lab_pin.sym} 420 100 0 1 {name=l12 sig_type=std_logic lab=vp}
