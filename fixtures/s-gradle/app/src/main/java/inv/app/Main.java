package inv.app;

import inv.Stock;
import java.util.ArrayList;
import java.util.List;

public class Main {
    public static void main(String[] args) {
        Stock s = new Stock();
        s.add("x", 1);
        List names = new ArrayList();
        System.out.println(s.count("x") + " " + names.size());
    }
}
