resource "aws_key_pair" "bank-key" {
    key_name = "bank-server-key"
    public_key = file("bank-key.pub")
  
}