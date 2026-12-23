# language: nl
Functionaliteit: Winkelmand

  Achtergrond:
    Gegeven een lege mand

  Scenario: korting boven een grens
    Als ik 3 maal "thee" van 4.50 toevoeg
    Dan is het totaal 13.50

  Abstract Scenario: korting
    Als ik <aantal> maal "koffie" van 10.00 toevoeg
    Dan is het totaal <totaal>

    Voorbeelden:
      | aantal | totaal |
      | 4      | 40.00  |
      | 5      | 45.00  |
      | 10     | 90.00  |

  @later
  Scenario: retour
    Als ik iets terugbreng
