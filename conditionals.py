# # # hello checker


# # string = input("Enter a greeting: ").lower().strip()
# # if string.startswith("hello"):
# #     print("$0")
# # elif string.startswith("h"):
# #     print("$20")
# # else :
# #     print("$100")


# # # match case


# # string = input("What is the Answer to the Great Question of Life, the Universe, and Everything?: ").lower().strip()
# # # if string == "42" or string == "forty-two" or string == "forty two":
# # #     print("Yes")
# # # else:
# # #     print("No")

# # match string:
# #     case "42" | "forty-two" | "forty two":
# #         print("Yes")
# #     case _:
# #         print("No")

# #file type
# string = input("Enter a file name with extension: ").lower().strip()
# match string.split(".")[-1]:
#     case "gif" | "jpg" | "jpeg" | "png":
#         print("image")
#     case "txt" | "md":
#         print("text")
#     case "zip" | "tar" | "gz":
#         print("archive")
#     case _:
#         print("unknown")

x, y, z = input("Enter calculation for two numbers: ").split(" ")
x =float(x)
z = float(z)
match y:
    case "+":
        print(f"{x + z:.1f}")
    case "-":
        print(f"{x - z:.1f}")
    case "*":
        print(f"{x * z:.1f}")
    case "/":
        print(f"{x / z:.1f}")