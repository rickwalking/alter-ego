Feature: The topic search asks first the engine that answers
  As the owner of an automatic carousel
  I want the web search to return pages every time there are some
  So that a run does not stop because one engine was slow

  Scenario: The engine that answers is asked alone
    Given a topic to research
    When the first engine has pages
    Then they are returned and no other engine is asked

  Scenario: A first engine that fails does not end the search
    Given a topic to research
    When the first engine fails
    Then the pages of the other engines are returned

  Scenario: A row without a full web address is not a page
    Given a first engine that gives only broken links
    When the web is searched
    Then those rows are left out and the other engines are asked

  Scenario: No engine answers
    Given a topic to research
    When every engine fails
    Then the search reports the failure
