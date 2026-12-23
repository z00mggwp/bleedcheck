> **Note:** This project is no longer actively developed. The code and releases stay available.

# Bleed Check

**Is this picture ready for the printer?** A Krita plugin that finds what a print shop would send back, before you pay for 100 postcards with a white line at the edge.

![Bleed Check beside a postcard in Krita: the paint stops before the edge at the bottom and on the right](docs/window.png)

## What it checks

| | |
| --- | --- |
| **Bleed** | Is the canvas larger than the finished print, and does the paint really go on to its edge on all four sides? |
| **Resolution** | How many pixels per inch are left on paper, whatever number is written in the file |
| **Shape** | How many millimetres are cut off when the picture does not have the shape of the paper |
| **Transparent parts** | They become the colour of the paper |
| **Glowing colours** | How much of an RGB picture is brighter than ink can be |
| **Too much ink** | More than 300% in CMYK, which does not dry |
| **Texts** | Letters closer than 3 mm to the cut |
| **The file** | Colour models that cannot be printed, floating point colours, a missing profile |

**Show where it is cut** puts guides on the picture, so that you see what falls away.

It knows A3 to A6, US Letter, comic and manga pages, business cards, stickers and posters, and any other size in millimetres. It never changes your picture.

## Install

1. Download `bleedcheck.zip` from the [newest release](https://github.com/z00mggwp/bleedcheck/releases/latest). Do not unpack it.
2. In Krita: **Tools > Scripts > Import Python Plugin from File**, choose the zip and say yes to switching it on.
3. Restart Krita. Open a picture and choose **Tools > Scripts > Bleed Check**.

Tested in Krita 5.0 and 5.2 on Linux.

## Good to know

- **What is bleed?** Paper is cut in stacks, and never exactly. So the picture goes on for some millimetres (mostly 3) that are cut off. Ask your print shop how much it wants.
- The numbers are the usual ones. If your print shop says something else, the print shop is right.
- Glowing colours are an estimate from the RGB numbers. **View > Soft Proofing** with the profile of your print shop is better.
- It looks at 120 rows of the picture and all of its edges, so a tiny transparent hole can be missed.
- A drawing that already has a white margin inside the cut needs no bleed and is not reported.

MIT
