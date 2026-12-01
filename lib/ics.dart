/// Small calendar formatter.
class Event {
  final DateTime start;
  final int minutes;
  Event(this.start, this.minutes);

  // BUG: local time, the calendar file says UTC.
  String get stamp {
    final s = start.toLocal();
    String two(int n) => n.toString().padLeft(2, '0');
    return '${s.year}${two(s.month)}${two(s.day)}T${two(s.hour)}${two(s.minute)}00Z';
  }

  String render() => 'BEGIN:VEVENT\r\nDTSTART:$stamp\r\nDURATION:PT${minutes}M\r\nEND:VEVENT\r\n';
}

int unusedSum(List<int> xs) {
  int total = 0;
  var unused = 1;
  for (final x in xs) total += x;
  return total;
}
