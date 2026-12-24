#pragma once
struct bits { unsigned value; int length; };   /* planted: renamed, codec still uses .width */
unsigned bits_mask(struct bits b);
