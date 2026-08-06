# calc_mppt_as_b2b
small custom Home Assistant integration used to do the calculations necessary to "mis-use" a mppt solar charge as a controllable B2B charger.
Taylored to my (and my boat's) specific needs.  
Safety must never depend on software, so in a MPPT 100/15 I use a 20 A fuse on the 12V output (built into the MPPT) and an additional 7.5 A fuse on the 24V input side.  
This integration only does the calculations, the communication with the MPPT is done in https://github.com/Kurs270/victron_mppt_ha

## Installation:
copy the files into a directory under config/custom_components  
name the directory "mppt_b2b_ctrl"  
add this to your config.yaml  
`mppt_b2b_ctrl:`
