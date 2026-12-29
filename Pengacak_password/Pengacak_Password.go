package main

import "fmt"

func main() {
	var password_awal, batas, pos, kunci, digit, jumlah_digit, digit_baru, sementara, jumlah_simbol int
	var simbol string
	var huruf rune
	fmt.Println("====================================")
	fmt.Println("||  Program penguat Password     ||")
	fmt.Println("====================================")
	fmt.Println("GUIDELINES\nAturan password\n - password harus minimal 8 digit dan maksimal 18 digit\n - password harus berupa angka lebih dari 0\n Aturan Posisi Digit\n - Posisi digit harus lebih dari 0\n - Posisi digit tidak boleh lebih dari jumlah digit password\n Aturan Kunci\n - Kunci berupa angka\n - Kunci antara 1 - 9")
	fmt.Print("(?) masukkan password awal: ")
	fmt.Scan(&password_awal)

	sementara = password_awal
	for sementara > 0 {
		jumlah_digit++
		sementara = sementara / 10
	}

	if jumlah_digit <= 7 || jumlah_digit > 18 {
		fmt.Println("(-) Password tidak valid")
		return
	}

	fmt.Print("(?) mau mulai dari digit berapa : ")
	fmt.Scan(&batas)

	if batas < 1 {
		fmt.Println("(-) Posisi digit tidak valid")
		return
	}
	if batas > jumlah_digit {
		fmt.Println("(-) Posisi digit tidak valid")
		return
	}

	fmt.Print("(?) masukkan kunci : ")
	fmt.Scan(&kunci)
	if kunci < 1 || kunci > 9 {
		fmt.Println("(-) Kunci tidak valid")
		return
	}

	sementara = password_awal
	jumlah_simbol = 1
	pos = 1
	fmt.Println("====================================")
	fmt.Println("||  Hasil penguatan Password     ||")
	fmt.Println("====================================")
	fmt.Print("(+) password baru anda : ")

	for sementara > 0 {
		digit = sementara % 10
		if pos >= batas {
			if batas%2 == 0 && jumlah_simbol <= batas && jumlah_simbol%2 == 0 {
				simbol = "@"
				fmt.Print(simbol)
			} else if batas%2 == 0 && jumlah_simbol <= batas && jumlah_simbol%2 != 0 {
				simbol = "$"
				fmt.Print(simbol)
			}
			if batas%2 != 0 && jumlah_simbol <= batas && jumlah_simbol%2 == 0 {
				simbol = "#"
				fmt.Print(simbol)
			} else if batas%2 != 0 && jumlah_simbol <= batas && jumlah_simbol%2 != 0 {
				simbol = "!"
				fmt.Print(simbol)
			}
			jumlah_simbol++
			digit_baru = (digit + kunci) % 10
			if digit_baru == 4 {
				huruf = 'A'
				fmt.Printf("%c", huruf)
			} else if digit_baru == 1 {
				huruf = 'I'
				fmt.Printf("%c", huruf)
			} else if digit_baru == 0 {
				huruf = 'O'
				fmt.Printf("%c", huruf)
			} else if digit_baru == 3 {
				huruf = 'E'
				fmt.Printf("%c", huruf)
			} else if digit_baru == 8 {
				huruf = 'B'
				fmt.Printf("%c", huruf)
			} else {
				fmt.Print(digit_baru)
			}

		} else {
			fmt.Print(digit)
		}
		sementara = sementara / 10
		pos++
	}

	fmt.Println()
	fmt.Println("(+) password awal anda : ", password_awal)
	fmt.Println("(+) kunci anda : ", kunci)
	fmt.Println("====================================")
	fmt.Println("// jangan lupa simpan password baru anda //")
}
