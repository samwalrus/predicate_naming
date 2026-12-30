% Student eligibility for course via passed_course(Student, Course) grade threshold helper.
% Target: eligible_for_course/2

passed_course(Student, Course) :- grade(Student, Course, Score), Score >= 50.
eligible_for_course(Student, Course) :- prereq(Prereq, Course), passed_course(Student, Prereq), \+ passed_course(Student, Course).
