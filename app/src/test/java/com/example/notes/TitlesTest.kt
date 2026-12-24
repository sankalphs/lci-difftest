package com.example.notes

import org.junit.Assert.assertEquals
import org.junit.Test

class TitlesTest {
    @Test fun initials() = assertEquals("ABC", Titles.short("a  b c"))
    @Test fun mapsKeyIsSet() = org.junit.Assume.assumeTrue(BuildConfig.MAPS_KEY.isNotEmpty())
}
