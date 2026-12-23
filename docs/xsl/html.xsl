<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="html" encoding="UTF-8" indent="yes"/>
  <xsl:param name="build"/>
  <xsl:key name="id" match="chapter" use="@id"/>
  <xsl:variable name="labels" select="document('labels.xml')/labels"/>
  <xsl:template match="/book"><html data-build="{$build}"><body><h1><xsl:value-of select="title"/></h1><xsl:apply-templates select="chapter"/></body></html></xsl:template>
  <xsl:template match="chapter"><h2 id="{@id}"><xsl:value-of select="concat($labels/chapter, ' ', position(), ': ', title)"/></h2><xsl:apply-templates select="p|ref"/></xsl:template>
  <xsl:template match="p"><p><xsl:value-of select="."/></p></xsl:template>
  <xsl:template match="ref"><a><xsl:attribute name="href"><xsl:choose><xsl:when test="key('id', @to)">#<xsl:value-of select="@to"/></xsl:when><xsl:otherwise>#missing</xsl:otherwise></xsl:choose></xsl:attribute><xsl:value-of select="key('id', @to)/title"/></a></xsl:template>
</xsl:stylesheet>
