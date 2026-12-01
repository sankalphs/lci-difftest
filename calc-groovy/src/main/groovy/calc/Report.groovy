package calc

class Report {
    static List<String> names(File dir) { dir.list() as List } // BUG: order of the directory
    static String home() { System.getProperty('user.home') }
}
